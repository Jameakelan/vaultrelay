import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import vaultrelay as vr


class ShortcutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "Workspace ไทย & spaces"
        self.repo = self.base / "demo-app"
        self.repo.mkdir()

    def call(self, *args, expect=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            result = vr.main(list(args))
        self.assertEqual(result, expect, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def git_fixture(self):
        (self.repo / "package.json").write_text('{"dependencies":{"react":"*"}}')
        for command in (["init"], ["add", "."], ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "commit", "-m", "fixture"]):
            subprocess.run(["git", "-C", str(self.repo), *command], check=True, capture_output=True)

    def test_code_current_or_explicit_directory(self):
        self.root.mkdir()
        with patch.object(vr.shutil, "which", return_value="/bin/code"), patch.object(vr.subprocess, "run") as run:
            self.call("code")
            run.assert_called_once_with(["/bin/code", "."], cwd=Path.cwd().resolve(), check=True, timeout=30, capture_output=True, text=True)
            run.reset_mock()
            self.call("--workspace", str(self.root), "code")
            run.assert_called_once_with(["/bin/code", "."], cwd=self.root.resolve(), check=True, timeout=30, capture_output=True, text=True)

    def test_code_errors(self):
        with patch.object(vr.shutil, "which", return_value=None), patch.object(vr.subprocess, "run") as run:
            self.assertIn("not found on PATH", self.call("code", expect=1))
            self.assertIn("Directory does not exist", self.call("--workspace", str(self.root), "code", expect=1))
            run.assert_not_called()
        with patch.object(vr.shutil, "which", return_value="code"), patch.object(vr.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "code")):
            self.assertIn("Could not launch", self.call("code", expect=1))

    def test_positional_actual_clone_single_component(self):
        self.git_fixture()
        self.call("import", str(self.repo), "--non-interactive", "--mode", "frontend", "--path", str(self.root))
        cfg = vr.config_for(self.root)
        self.assertEqual(cfg["name"], "demo-app")
        self.assertEqual(cfg["project_origin"], "brownfield")
        self.assertTrue((self.root / "frontend/package.json").is_file())
        self.assertIn("imported-baseline-reviewed", vr.state(self.root)["gates"]["mvp"])

    def test_positional_hybrid_and_explicit_sources(self):
        self.git_fixture()
        self.call("import", str(self.repo), "--non-interactive", "--mode", "all", "--repo-role", "frontend", "--source", "mcp=new", "--path", str(self.root))
        cfg = vr.config_for(self.root)
        self.assertEqual(cfg["project_origin"], "hybrid")
        self.assertEqual(cfg["component_sources"]["frontend"]["kind"], "git")
        self.assertEqual(cfg["component_sources"]["backend"]["kind"], "new")
        self.assertTrue((self.root / "mcp/mcp-project.json").is_file())

    def test_interactive_role_selection_and_confirm(self):
        self.git_fixture()
        answers = ["2", "1", "1"]  # choose frontend for supplied URL, new backend, confirm
        with patch("builtins.input", side_effect=answers):
            # All ordinary wizard settings prefilled; only role/source/confirmation are prompted.
            self.call("import", str(self.repo), "--name", "Demo", "--mode", "both", "--backend", "FastAPI", "--frontend", "React", "--database", "None", "--agent", "Codex", "--test", "Manual", "--ci", "None", "--workspace-mcp", "off", "--version", "0.1.0", "--path", str(self.root))
        self.assertEqual(vr.config_for(self.root)["component_sources"]["frontend"]["kind"], "git")

    def test_validation_no_clone(self):
        url = "https://github.com/OWNER/REPO.git"
        common = ["--non-interactive", "--path", str(self.root)]
        with patch("vaultrelay_integrations.clone") as clone:
            self.assertIn("requires --mode", self.call("import", url, *common, expect=1))
            self.assertIn("Select --repo-role", self.call("import", url, "--mode", "both", *common, expect=1))
            self.assertIn("must not already", self.call("import", url, "--mode", "frontend", "--repo-role", "frontend", "--source", "frontend=new", *common, expect=1))
            self.assertIn("must be selected", self.call("import", url, "--mode", "frontend", "--repo-role", "mcp", *common, expect=1))
            self.assertIn("import only", self.call("init", url, *common, expect=1))
            self.assertIn("requires a positional", self.call("import", "--repo-role", "backend", *common, expect=1))
            self.assertIn("without embedded credentials", self.call("import", "https://token:secret@github.com/OWNER/REPO.git", "--mode", "frontend", *common, expect=1))
            clone.assert_not_called()
        self.assertFalse(self.root.exists())


if __name__ == "__main__":
    unittest.main()
