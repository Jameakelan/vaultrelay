import contextlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote

import vaultrelay as vr


class ObsidianTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "Demo ไทย #1"
        self.call("init", "--non-interactive", "--name", "Demo", "--mode", "frontend",
                  "--frontend", "Flutter", "--path", str(self.root))
        self.dashboard = self.root / "obsidian" / "Current-Cycle.md"
        self.uri = "obsidian://open?path=" + quote(str(self.dashboard.resolve()), safe="")

    def call(self, *args, expect=0, workspace=None):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            rc = vr.main(["--workspace", str(self.root if workspace is None else workspace), *args])
        self.assertEqual(rc, expect, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def test_alias_and_encoded_uri_no_launch(self):
        with patch.object(vr.subprocess, "run") as run:
            self.assertEqual(self.call("obsidian", "--uri").strip(), self.uri)
            self.assertEqual(self.call("obs", "--uri", workspace=self.root / "frontend").strip(), self.uri)
            run.assert_not_called()

    def test_macos_and_linux_launcher(self):
        for platform, launcher in [("darwin", "open"), ("linux", "xdg-open")]:
            with self.subTest(platform=platform), patch.object(vr.sys, "platform", platform), patch.object(vr.subprocess, "run") as run:
                self.assertIn("launch requested", self.call("obs"))
                run.assert_called_once_with([launcher, self.uri], check=True, timeout=15, capture_output=True, text=True)

    def test_windows_launcher(self):
        with patch.object(vr.sys, "platform", "win32"), patch.object(os, "startfile", create=True) as start:
            self.call("obsidian")
            start.assert_called_once_with(self.uri)

    def test_setup_opens_manager(self):
        with patch.object(vr.sys, "platform", "darwin"), patch.object(vr.subprocess, "run") as run:
            self.assertIn("Open folder as vault", self.call("obs", "--setup"))
            self.assertEqual(run.call_args.args[0], ["open", "obsidian://choose-vault"])

    def test_launcher_failure_and_unsupported_platform(self):
        for error in (FileNotFoundError("missing"), subprocess.CalledProcessError(1, "open"), subprocess.TimeoutExpired("open", 15)):
            with self.subTest(error=error), patch.object(vr.sys, "platform", "darwin"), patch.object(vr.subprocess, "run", side_effect=error):
                self.assertIn("Could not launch Obsidian", self.call("obs", expect=1))
        with patch.object(vr.sys, "platform", "other"):
            self.assertIn("Unsupported desktop platform", self.call("obs", expect=1))

    def test_missing_workspace_or_dashboard(self):
        with patch.object(vr.subprocess, "run") as run:
            self.assertIn("No VaultRelay workspace", self.call("obs", workspace=self.root.parent, expect=1))
            self.dashboard.unlink()
            self.assertIn("dashboard is missing", self.call("obs", expect=1))
            run.assert_not_called()

    def test_launch_does_not_change_workspace(self):
        def snapshot():
            return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        with patch.object(vr.sys, "platform", "darwin"), patch.object(vr.subprocess, "run"):
            self.call("obs")
        self.assertEqual(before, snapshot())


if __name__ == "__main__":
    unittest.main()
