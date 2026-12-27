import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import vaultrelay as vr

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError:
    HAS_MCP = False
else:
    HAS_MCP = True


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "workspace with spaces"

    def tearDown(self):
        self.tmp.cleanup()

    def generate(self, mode="both", agent="Codex", mcp="handoff"):
        with contextlib.redirect_stdout(io.StringIO()):
            rc = vr.main(["init", "--non-interactive", "--name", "Demo", "--path", str(self.root),
                          "--mode", mode, "--agent", agent, "--mcp", mcp])
        self.assertEqual(rc, 0)

    def test_config_paths_and_roles(self):
        self.generate()
        self.assertIn('"backend"', (self.root / "backend/.codex/config.toml").read_text())
        self.assertIn('"frontend"', (self.root / "frontend/.codex/config.toml").read_text())
        data = json.loads((self.root / ".vaultrelay/mcp/local/backend.json").read_text())["mcpServers"]["vaultrelay"]
        self.assertEqual(data["args"][2], str(self.root))
        self.assertTrue(Path(data["command"]).is_absolute())
        self.assertIn("--allow-handoff", data["args"])
        self.assertTrue((self.root / ".vaultrelay/mcp/local/qa.json").exists())
        self.assertIn(".codex/config.toml", (self.root / "backend/.gitignore").read_text())

    def test_frontend_only_read_only(self):
        self.generate(mode="frontend", agent="Claude Code", mcp="read-only")
        self.assertFalse((self.root / ".vaultrelay/mcp/local/backend.json").exists())
        self.assertFalse((self.root / "backend").exists())
        data = json.loads((self.root / "frontend/.mcp.json").read_text())["mcpServers"]["vaultrelay"]
        self.assertNotIn("--allow-handoff", data["args"])
        self.assertEqual(data["args"][-1], "frontend")

    def test_vscode_config(self):
        self.generate(mode="backend", agent="GitHub Copilot")
        data = json.loads((self.root / "backend/.vscode/mcp.json").read_text())["servers"]["vaultrelay"]
        self.assertEqual(data["type"], "stdio")
        self.assertIn("--allow-handoff", data["args"])

    def test_mcp_opt_out(self):
        self.generate(mcp="off")
        self.assertFalse((self.root / ".vaultrelay/mcp").exists())
        self.assertFalse((self.root / "backend/.codex/config.toml").exists())
        # Existing/off workspaces can still obtain an explicit connection snippet.
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(vr.main(["--workspace", str(self.root), "mcp-config", "--role", "backend"]), 0)
        self.assertNotIn("--allow-handoff", json.loads(output.getvalue())["mcpServers"]["vaultrelay"]["args"])


@unittest.skipUnless(HAS_MCP, "Install the optional MCP extra for protocol tests")
class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "workspace"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(vr.main(["init", "--non-interactive", "--name", "Demo",
                                      "--path", str(self.root), "--mcp", "handoff"]), 0)

    def tearDown(self):
        self.tmp.cleanup()

    def params(self, role, write=False):
        launch = vr.mcp_launch(self.root, role, write)
        return StdioServerParameters(command=launch["command"], args=launch["args"])

    async def test_read_only_tools_and_scope(self):
        async with stdio_client(self.params("backend")) as (read, write):
            async with ClientSession(read, write) as client:
                await client.initialize()
                names = {tool.name for tool in (await client.list_tools()).tools}
                self.assertEqual(names, {"get_project_context", "get_current_cycle", "list_documents", "read_document", "search_documents", "get_api_contract", "get_inbox"})
                ctx = await client.call_tool("get_project_context", {})
                self.assertFalse(ctx.isError)
                self.assertEqual(ctx.structuredContent["role"], "backend")
                self.assertEqual(ctx.structuredContent["stage"], "mvp")
                path_list = await client.call_tool("list_documents", {})
                self.assertIn("01-Lifecycle/v0.1.0/01-MVP/MVP.md", path_list.structuredContent["paths"])
                design_path = "01-Lifecycle/v0.1.0/01-MVP/System-Design.md"
                self.assertIn(design_path, path_list.structuredContent["paths"])
                design = await client.call_tool("read_document", {"path": design_path})
                self.assertIn("```plantuml", design.structuredContent["content"])
                api = await client.call_tool("get_api_contract", {})
                self.assertIn("openapi", api.structuredContent["content"])
                found = await client.call_tool("search_documents", {"query": "API contract"})
                self.assertTrue(found.structuredContent["matches"])
                for path in ("../backend/README.md", "/etc/passwd", "_workflow/project.json", "03-Agent-Communication/README.md"):
                    denied = await client.call_tool("read_document", {"path": path})
                    self.assertTrue(denied.isError, path)
                target = self.root / "secret.md"
                target.write_text("private")
                (vr.vault(self.root) / "00-Knowledge/escape.md").symlink_to(target)
                denied = await client.call_tool("read_document", {"path": "00-Knowledge/escape.md"})
                self.assertTrue(denied.isError)

    async def test_two_agent_handoff(self):
        async with stdio_client(self.params("backend", True)) as (br, bw):
            async with ClientSession(br, bw) as backend:
                await backend.initialize()
                names = {tool.name for tool in (await backend.list_tools()).tools}
                self.assertIn("send_handoff", names)
                self.assertNotIn("advance", names)
                result = await backend.call_tool("send_handoff", {"to": "frontend", "subject": "API ready", "body": "Review contract", "refs": ["API-001"]})
                self.assertFalse(result.isError)
                msg = result.structuredContent
                self.assertEqual(msg["from"], "backend")
                unauthorized = await backend.call_tool("acknowledge_handoff", {"message_id": msg["id"]})
                self.assertTrue(unauthorized.isError)
                backend_inbox = await backend.call_tool("get_inbox", {})
                self.assertEqual(backend_inbox.structuredContent["total"], 0)
                async with stdio_client(self.params("frontend", True)) as (fr, fw):
                    async with ClientSession(fr, fw) as frontend:
                        await frontend.initialize()
                        inbox = await frontend.call_tool("get_inbox", {})
                        self.assertEqual(inbox.structuredContent["messages"][0]["id"], msg["id"])
                        ack = await frontend.call_tool("acknowledge_handoff", {"message_id": msg["id"]})
                        self.assertFalse(ack.isError)
                        inbox = await frontend.call_tool("get_inbox", {})
                        self.assertEqual(inbox.structuredContent["total"], 0)
                        historical = await frontend.call_tool("get_inbox", {"include_acknowledged": True})
                        self.assertTrue(historical.structuredContent["messages"][0]["acknowledged"])


if __name__ == "__main__":
    unittest.main()
