import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import vaultrelay as vr


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "demo"

    def tearDown(self):
        self.temp.cleanup()

    def call(self, *args, expect=0, workspace=True):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            rc = vr.main((["--workspace", str(self.root)] if workspace else []) + list(args))
        self.assertEqual(rc, expect, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def init(self, mode="both"):
        flags = ["--backend", "FastAPI"] if mode == "backend" else ["--frontend", "Flutter"] if mode == "frontend" else ["--backend", "FastAPI", "--frontend", "Flutter"]
        self.call("init", "--non-interactive", "--name", "Demo", "--mode", mode, "--path", str(self.root), *flags)
        return vr.config_for(self.root)

    def finish_stage(self):
        st = vr.state(self.root)
        for gate in st["gates"][st["stage"]]:
            self.call("record", gate, "--evidence", "test fixture evidence", "--by", "fixture owner")
        self.call("advance")

    def test_both_and_full_lifecycle(self):
        cfg = self.init()
        self.assertEqual(cfg["components"], ["backend", "frontend"])
        self.assertTrue((self.root / "backend/AGENTS.md").is_file())
        self.assertTrue((self.root / "frontend/AGENTS.md").is_file())
        self.call("advance", expect=1)
        self.call("next", "--version", "0.2.0", expect=1)
        self.finish_stage()
        self.assertEqual(vr.state(self.root)["stage"], "dev")
        self.finish_stage()
        self.assertEqual(vr.state(self.root)["stage"], "test")
        self.call("return-dev", "--reason", "Defect", "--by", "qa")
        self.assertTrue(all(v is None for v in vr.state(self.root)["gates"]["dev"].values()))
        self.finish_stage()
        self.finish_stage()
        self.finish_stage()
        self.assertEqual(vr.state(self.root)["status"], "released")
        self.assertTrue((vr.cycle_path(self.root, "0.1.0") / "release-baseline.json").exists())
        self.call("next", "--version", "0.1.0", expect=1)
        self.call("next", "--version", "0.2.0")
        self.assertEqual(vr.state(self.root)["stage"], "mvp")
        self.assertEqual(vr.state(self.root)["previous_version"], "0.1.0")
        prior = vr.read_json(vr.cycle_state(self.root, "0.1.0"))
        self.assertEqual(prior["status"], "released")
        self.assertIn("v0.1.0/04-RELEASE/Baseline", (vr.cycle_path(self.root, "0.2.0") / "01-MVP/MVP.md").read_text())

    def test_backend_only(self):
        self.init("backend")
        self.assertFalse((self.root / "frontend").exists())
        self.assertNotIn("frontend-implementation", vr.state(self.root)["gates"]["dev"])
        self.call("message", "--from", "backend", "--to", "frontend", "--subject", "x", "--body", "y", expect=1)

    def test_frontend_only(self):
        cfg = self.init("frontend")
        self.assertFalse((self.root / "backend").exists())
        self.assertNotIn("database", cfg)
        self.assertNotIn("backend-implementation", vr.state(self.root)["gates"]["dev"])

    def test_non_overwrite(self):
        self.init()
        before = (vr.meta(self.root) / "project.json").read_bytes()
        self.call("init", "--non-interactive", "--name", "Other", "--path", str(self.root), expect=1)
        self.assertEqual(before, (vr.meta(self.root) / "project.json").read_bytes())

    def test_message_ack(self):
        self.init()
        self.finish_stage()
        self.call("message", "--from", "backend", "--to", "frontend", "--subject", "API ready", "--body", "Review contract", "--ref", "API-001")
        msg = next((vr.message_dir(self.root) / "data").glob("*.json"))
        ident = json.loads(msg.read_text())["id"]
        self.assertIn(ident, self.call("inbox", "--to", "frontend"))
        self.call("ack", ident, "--to", "backend", expect=1)
        self.call("ack", ident, "--to", "frontend")
        self.assertNotIn(ident, self.call("inbox", "--to", "frontend"))
        self.assertIn(ident, self.call("inbox", "--to", "frontend", "--all"))
        self.call("ack", ident, "--to", "frontend", expect=1)
        self.call("ack", "../../project", "--to", "frontend", expect=1)

    def test_interactive_setup(self):
        # Project name, mode, backend, special database, agent, test, CI, version, path, confirm.
        answers = ["Test App", "2", "1", "2", "1", "1", "1", "3", "0.1.0", str(self.root), "1"]
        with patch("builtins.input", side_effect=answers):
            self.call("init")
        cfg = vr.config_for(self.root)
        self.assertEqual(cfg["mode"], "backend")
        self.assertEqual(cfg["database"], "Supabase Postgres")
        self.assertEqual(cfg["agent"], "Codex")

    def test_interactive_cancel(self):
        answers = ["Test App", "3", "1", "1", "1", "1", "3", "0.1.0", str(self.root), "2"]
        with patch("builtins.input", side_effect=answers):
            self.call("init")
        self.assertFalse(self.root.exists())

    def test_component_cwd(self):
        self.init()
        self.assertEqual(vr.find_root(self.root / "backend"), self.root)
        self.assertEqual(vr.find_root(self.root / "obsidian"), self.root)

    def test_lock(self):
        self.init()
        with vr.lock(self.root):
            self.call("record", "scope-approved", "--by", "owner", "--evidence", "review", expect=1)


if __name__ == "__main__":
    unittest.main()
