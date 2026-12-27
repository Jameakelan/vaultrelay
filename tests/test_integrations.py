import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import vaultrelay as vr
import vaultrelay_integrations as vi


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.front = self.base / "existing frontend"
        self.front.mkdir()
        (self.front / "pubspec.yaml").write_text("dependencies:\n  flutter:\n    sdk: flutter\n")
        (self.front / "main.dart").write_text("void main() {}\n")
        (self.front / "AGENTS.md").write_text("# Existing instructions\nDo not modify business logic.\n")
        self.workspace = self.base / "workspace"

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, *args, expect=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            rc = vr.main(list(args))
        self.assertEqual(rc, expect, out.getvalue() + err.getvalue())
        return out.getvalue()

    def run_ws(self, *args, **kwargs):
        return self.call("--workspace", str(self.workspace), *args, **kwargs)

    def generate(self, mode="frontend", *extra):
        self.call("import", "--non-interactive", "--name", "Demo", "--mode", mode, "--path", str(self.workspace),
                  "--source", f"frontend=local:{self.front}", *extra)

    def snapshot(self, path):
        return {p.relative_to(path).as_posix(): p.read_bytes() for p in path.rglob("*") if p.is_file()}

    def test_brownfield_read_only_baseline_and_scan(self):
        before = self.snapshot(self.front)
        self.generate()
        self.assertEqual(before, self.snapshot(self.front))
        self.assertFalse((self.workspace / "frontend").exists())
        cfg = vr.config_for(self.workspace)
        self.assertEqual(cfg["project_origin"], "brownfield")
        self.assertEqual(vi.component_path(self.workspace, cfg, "frontend"), self.front)
        scan = json.loads(self.run_ws("scan"))
        self.assertIn("Flutter / Dart", scan["frontend"]["detected_stack"])
        self.assertIsNone(scan["frontend"]["git_commit"])
        self.assertIn("imported-baseline-reviewed", vr.state(self.workspace)["gates"]["mvp"])
        base = vi.baseline_path(self.workspace, "0.1.0")
        self.assertIn("not a released version", base.read_text())
        self.run_ws("baseline", "--by", "Owner", "--evidence", "Reviewed imported inventory")
        self.assertIsNotNone(vr.state(self.workspace)["gates"]["mvp"]["imported-baseline-reviewed"])
        self.assertEqual(vr.state(self.workspace)["stage"], "mvp")

    def test_hybrid_and_greenfield(self):
        self.generate("all", "--workspace-mcp", "handoff", "--agent", "Codex")
        cfg = vr.config_for(self.workspace)
        self.assertEqual(cfg["project_origin"], "hybrid")
        self.assertTrue((self.workspace / "backend/AGENTS.md").exists())
        self.assertTrue((self.workspace / "mcp/src/tools").is_dir())
        self.assertFalse((self.front / ".codex").exists())
        self.assertTrue((self.workspace / ".vaultrelay/mcp/local/frontend.json").is_file())
        self.call("init", "--non-interactive", "--name", "New", "--path", str(self.base / "new"))
        self.assertEqual(vr.config_for(self.base / "new")["project_origin"], "greenfield")

    def test_safe_merge_dry_run_preserves_and_idempotent(self):
        config = self.front / ".mcp.json"
        config.write_text(json.dumps({"mcpServers": {"other": {"command": "other"}}, "extra": True}))
        before = self.snapshot(self.front)
        self.generate("frontend", "--workspace-mcp", "handoff", "--agent", "Claude Code")
        self.run_ws("integrate", "--role", "frontend")
        self.assertEqual(before, self.snapshot(self.front))
        self.run_ws("integrate", "--role", "frontend", "--apply")
        self.assertTrue((self.front / "AGENTS.md").read_bytes().startswith(before["AGENTS.md"]))
        data = json.loads(config.read_text())
        self.assertIn("other", data["mcpServers"])
        self.assertIn("vaultrelay", data["mcpServers"])
        self.assertTrue(data["extra"])
        self.assertEqual((self.front / "main.dart").read_bytes(), before["main.dart"])
        after = self.snapshot(self.front)
        self.run_ws("integrate", "--role", "frontend", "--apply")
        self.assertEqual(after, self.snapshot(self.front))

    def test_conflict_and_symlink_refuse_without_changes(self):
        self.generate("frontend", "--workspace-mcp", "read-only", "--agent", "Claude Code")
        (self.front / ".mcp.json").write_text('{"mcpServers":{"vaultrelay":{"command":"different"}}}')
        before = self.snapshot(self.front)
        self.run_ws("integrate", "--role", "frontend", "--apply", expect=1)
        self.assertEqual(before, self.snapshot(self.front))
        (self.front / ".mcp.json").unlink()
        other = self.base / "other.json"
        other.write_text("{}")
        (self.front / ".mcp.json").symlink_to(other)
        self.run_ws("integrate", "--role", "frontend", "--apply", expect=1)
        self.assertEqual(other.read_text(), "{}")
        self.assertEqual((self.front / "AGENTS.md").read_bytes(), before["AGENTS.md"])

    def test_codex_merge_preserves_other_tables(self):
        (self.front / ".codex").mkdir()
        cfg = self.front / ".codex/config.toml"
        cfg.write_text('[mcp_servers.other]\ncommand = "other"\n')
        self.generate("frontend", "--workspace-mcp", "read-only", "--agent", "Codex")
        before = self.snapshot(self.front)
        if sys.version_info < (3, 11):
            self.run_ws("integrate", "--role", "frontend", "--apply", expect=1)
            self.assertEqual(before, self.snapshot(self.front))
        else:
            import tomllib
            self.run_ws("integrate", "--role", "frontend", "--apply")
            parsed = tomllib.loads(cfg.read_text())
            self.assertEqual(parsed["mcp_servers"]["other"]["command"], "other")
            self.assertIn("vaultrelay", parsed["mcp_servers"])
            self.assertEqual((self.front / "main.dart").read_bytes(), before["main.dart"])

    def test_interactive_import_wizard(self):
        # name, mode frontend, stack, agent, test, ci, workspace MCP, version, path, source, local path, confirm
        answers = ["Demo", "3", "1", "1", "1", "1", "3", "0.1.0", str(self.workspace), "2", str(self.front), "1"]
        with patch("builtins.input", side_effect=answers):
            self.call("import")
        self.assertEqual(vr.config_for(self.workspace)["project_origin"], "brownfield")

    def test_git_import_clones_and_records_commit(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.front), *args], text=True).strip()
        git("init")
        git("add", ".")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "commit", "-m", "fixture")
        head = git("rev-parse", "HEAD")
        self.call("import", "--non-interactive", "--name", "Git", "--mode", "frontend", "--path", str(self.workspace), "--source", f"frontend=git:{self.front}")
        self.assertEqual(git("rev-parse", "HEAD"), head)
        self.assertTrue((self.workspace / "frontend/main.dart").exists())
        self.assertEqual(json.loads(self.run_ws("scan"))["frontend"]["git_commit"], head)
        self.assertEqual((self.workspace / "frontend/AGENTS.md").read_text(), (self.front / "AGENTS.md").read_text())

    def test_attach_adds_component_and_protects_existing_docs(self):
        self.call("init", "--non-interactive", "--name", "Demo", "--mode", "backend", "--path", str(self.workspace))
        mvp = vr.cycle_path(self.workspace, "0.1.0") / "01-MVP/MVP.md"
        mvp.write_text("my requirements")
        self.run_ws("attach", "--role", "frontend", "--source", f"local:{self.front}", "--stack", "Flutter")
        self.assertEqual(mvp.read_text(), "my requirements")
        self.assertTrue((vr.cycle_path(self.workspace, "0.1.0") / "02-DEV/Frontend-Spec.md").exists())
        self.assertEqual(vr.config_for(self.workspace)["mode"], "both")
        self.assertIn("frontend-implementation", vr.state(self.workspace)["gates"]["dev"])
        self.run_ws("attach", "--role", "mcp", "--source", "new")
        self.assertEqual(vr.config_for(self.workspace)["mode"], "all")
        self.assertTrue((self.workspace / "mcp/mcp-project.json").exists())
        self.run_ws("attach", "--role", "frontend", "--source", "new", expect=1)
        self.run_ws("doctor")

    def test_doctor_missing_component_and_invalid_source(self):
        self.generate()
        self.front.rename(self.base / "moved")
        self.run_ws("doctor", expect=1)
        bad = self.base / "bad"
        self.call("import", "--non-interactive", "--name", "Bad", "--mode", "frontend", "--path", str(bad), "--source", "frontend=git:ext::cmd", expect=1)
        self.assertFalse(bad.exists())

    def test_no_import_gate_on_next_cycle(self):
        self.generate()
        for stage in vr.STAGES:
            for gate in vr.state(self.workspace)["gates"][stage]:
                self.run_ws("record", gate, "--by", "fixture", "--evidence", "fixture evidence")
            self.run_ws("advance")
        self.run_ws("next", "--version", "0.2.0")
        self.assertNotIn("imported-baseline-reviewed", vr.state(self.workspace)["gates"]["mvp"])


if __name__ == "__main__":
    unittest.main()
