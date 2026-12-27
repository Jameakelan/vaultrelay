import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import vaultrelay as vr

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError:
    HAS_MCP = False
else:
    HAS_MCP = True


class ProductMCPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def call(self, *args, expect=0):
        with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as err:
            result = vr.main(list(args))
        self.assertEqual(result, expect, output.getvalue() + err.getvalue())
        return output.getvalue()

    def generate(self, mode, *flags):
        root = self.base / mode
        self.call("init", "--non-interactive", "--name", "Demo", "--mode", mode, "--path", str(root), *flags)
        return root

    def test_all_seven_combinations(self):
        expected = {
            "backend": {"backend"}, "frontend": {"frontend"}, "mcp": {"mcp"},
            "both": {"backend", "frontend"}, "backend-mcp": {"backend", "mcp"},
            "frontend-mcp": {"frontend", "mcp"}, "all": {"backend", "frontend", "mcp"}
        }
        self.assertEqual(set(vr.MODES), set(expected))
        for mode, components in expected.items():
            with self.subTest(mode=mode):
                root = self.generate(mode)
                cfg = vr.config_for(root)
                self.assertEqual(set(cfg["components"]), components)
                self.assertEqual({r for r in ("backend", "frontend", "mcp") if (root / r / "AGENTS.md").exists()}, components)
                st = vr.state(root)
                for role in ("backend", "frontend", "mcp"):
                    self.assertEqual(f"{role}-implementation" in st["gates"]["dev"], role in components)
                cycle = vr.cycle_path(root, "0.1.0")
                self.assertEqual((cycle / "02-DEV/openapi.yaml").exists(), bool(components & {"backend", "frontend"}))
                self.assertEqual((cycle / "02-DEV/mcp-capabilities.yaml").exists(), "mcp" in components)
                self.assertEqual("mcp-protocol-tests" in st["gates"]["test"], "mcp" in components)
                self.assertFalse((root / ".vaultrelay/mcp").exists())

    def test_product_and_workspace_mcp_are_independent(self):
        root = self.generate("all", "--mcp-stack", "TypeScript (MCP SDK)", "--mcp-transport", "streamable-http", "--workspace-mcp", "handoff", "--agent", "Codex")
        cfg = vr.config_for(root)
        self.assertEqual(cfg["mcp_stack"], "TypeScript (MCP SDK)")
        self.assertEqual(cfg["mcp_transport"], "streamable-http")
        self.assertEqual(cfg["mcp"], "handoff")
        self.assertEqual(vr.find_root(root / "mcp"), root)
        for path in ("mcp/README.md", "mcp/src/README.md", "mcp/tests/README.md", "mcp/.env.example", "mcp/mcp-project.json", ".vaultrelay/mcp/README.md", ".vaultrelay/mcp/local/mcp.json", "mcp/.codex/config.toml"):
            self.assertTrue((root / path).is_file(), path)
        self.assertIn("product MCP server", (root / "mcp/README.md").read_text())
        self.assertFalse((root / "mcp/local").exists())
        conf = json.loads((root / ".vaultrelay/mcp/local/mcp.json").read_text())["mcpServers"]["vaultrelay"]
        self.assertEqual(conf["args"][-2:], ["mcp", "--allow-handoff"])
        self.assertIn("/.vaultrelay/mcp/local/", (root / ".gitignore").read_text())
        self.assertEqual(json.loads((root / "mcp/mcp-project.json").read_text())["transport"], "streamable-http")

    def test_mcp_full_lifecycle_and_new_cycle(self):
        root = self.generate("mcp")
        def call(*args, **kwargs):
            return self.call("--workspace", str(root), *args, **kwargs)
        for stage in vr.STAGES:
            self.assertEqual(vr.state(root)["stage"], stage)
            call("advance", expect=1)
            for gate in vr.state(root)["gates"][stage]:
                call("record", gate, "--evidence", "fixture evidence", "--by", "fixture owner")
            call("advance")
        self.assertEqual(vr.state(root)["status"], "released")
        old = vr.cycle_path(root, "0.1.0")
        for path in ("01-MVP/MCP-Requirements.md", "02-DEV/MCP-Spec.md", "02-DEV/MCP-Contract.md", "03-TEST/MCP-Test-Plan.md", "04-RELEASE/MCP-Release.md"):
            self.assertTrue((old / path).exists(), path)
        call("next", "--version", "0.2.0")
        self.assertTrue((vr.cycle_path(root, "0.2.0") / "04-RELEASE/MCP-Release.md").exists())
        self.assertEqual(vr.state(root)["previous_version"], "0.1.0")

    def test_validation_and_existing_legacy_layout(self):
        self.call("init", "--non-interactive", "--name", "Bad", "--mode", "backend", "--mcp-stack", "Python", "--path", str(self.base / "bad"), expect=1)
        self.assertFalse((self.base / "bad").exists())
        root = self.generate("both", "--mcp", "read-only")
        # Simulate an existing v0.2.0 workspace with old config folder.
        (root / ".vaultrelay/mcp").rename(root / "mcp")
        cfg = vr.config_for(root)
        cfg["generator_version"] = "0.2.0"
        vr.write_json(vr.meta(root) / "project.json", cfg)
        self.call("--workspace", str(root), "status")
        out = self.call("--workspace", str(root), "mcp-config", "--role", "backend")
        self.assertIn("vaultrelay", json.loads(out)["mcpServers"])
        self.assertTrue((root / "mcp/local/backend.json").exists())

    def test_interactive_mcp_selection(self):
        root = self.base / "interactive"
        answers = ["Demo", "4", "1", "1", "1", "3", "2", "2", "0.1.0", str(root), "1"]
        with patch("builtins.input", side_effect=answers):
            self.call("init")
        self.assertEqual(vr.config_for(root)["mcp_stack"], "TypeScript (MCP SDK)")
        self.assertEqual(vr.config_for(root)["mcp_transport"], "streamable-http")
        self.assertEqual(vr.config_for(root)["mcp"], "read-only")


@unittest.skipUnless(HAS_MCP, "Install optional MCP extra")
class ProductMCPProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_role_can_read_contract_and_send_handoff(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "demo"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vr.main(["init", "--non-interactive", "--name", "Demo", "--mode", "mcp", "--path", str(root), "--workspace-mcp", "handoff"]), 0)
            launch = vr.mcp_launch(root, "mcp", True)
            async with stdio_client(StdioServerParameters(command=launch["command"], args=launch["args"])) as (read, write):
                async with ClientSession(read, write) as client:
                    await client.initialize()
                    names = {tool.name for tool in (await client.list_tools()).tools}
                    self.assertIn("get_mcp_contract", names)
                    self.assertNotIn("get_api_contract", names)
                    result = await client.call_tool("get_mcp_contract", {})
                    self.assertFalse(result.isError)
                    self.assertIn("tools: []", result.structuredContent["content"])
                    msg = await client.call_tool("send_handoff", {"to": "qa", "subject": "MCP draft", "body": "Review capabilities"})
                    self.assertFalse(msg.isError)
                    self.assertEqual(msg.structuredContent["from"], "mcp")


if __name__ == "__main__":
    unittest.main()
