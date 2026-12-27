import contextlib
import io
from pathlib import Path
import re
import tempfile
import unittest

import vaultrelay as vr


class SystemDesignTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "demo"

    def call(self, *args, expect=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            rc = vr.main(["--workspace", str(self.root), *args])
        self.assertEqual(rc, expect, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def init(self, mode="frontend", *extra):
        self.call("init", "--non-interactive", "--name", "Demo", "--mode", mode, "--path", str(self.root), *extra)

    def mvp(self, version="0.1.0"):
        return vr.cycle_path(self.root, version) / "01-MVP"

    def record(self, gate, expect=0):
        return self.call("record", gate, "--by", "Fixture reviewer", "--evidence", "Fixture review", expect=expect)

    def finish(self):
        st = vr.state(self.root)
        for gate in st["gates"][st["stage"]]:
            self.record(gate)
        self.call("advance")

    def test_design_documents_and_diagrams_all_modes(self):
        for mode, roles in vr.MODES.items():
            with self.subTest(mode=mode):
                self.root = self.base / mode
                self.init(mode)
                doc = (self.mvp() / "System-Design.md").read_text()
                diagrams = re.findall(r"```plantuml\n(.*?)\n```", doc, re.S)
                self.assertEqual(len(diagrams), 3)
                for diagram in diagrams:
                    self.assertTrue(diagram.startswith("@startuml\n"))
                    self.assertTrue(diagram.endswith("@enduml"))
                for role in ("backend", "frontend", "mcp"):
                    self.assertEqual(f" as {role}" in diagrams[0], role in roles)
                trace = (self.mvp() / "Traceability-Matrix.md").read_text()
                for token in ("REQ-XXX", "AC-XXX", "DES-XXX", "TC-XXX", "Not executed"):
                    self.assertIn(token, trace)
                self.assertIn(vr.DESIGN_GATE, vr.state(self.root)["gates"]["mvp"])
                self.assertIn("System-Design", (vr.vault(self.root) / "Current-Cycle.md").read_text())
                self.assertIn("Traceability-Matrix", (vr.cycle_path(self.root, "0.1.0") / "03-TEST/Test-Case-Template.md").read_text())

    def test_design_gate_order_and_reapproval(self):
        self.init("all")
        self.assertIn("Approve MVP requirements", self.record(vr.DESIGN_GATE, expect=1))
        for gate in vr.state(self.root)["gates"]["mvp"]:
            if gate != vr.DESIGN_GATE:
                self.record(gate)
        self.assertIn(vr.DESIGN_GATE, self.call("advance", expect=1))
        self.record(vr.DESIGN_GATE)
        self.record("scope-approved")
        st = vr.state(self.root)
        self.assertIsNone(st["gates"]["mvp"][vr.DESIGN_GATE])
        self.assertEqual(st["history"][-2]["event"], "design-approval-invalidated")
        self.record(vr.DESIGN_GATE)
        self.call("advance")
        self.assertEqual(vr.state(self.root)["stage"], "dev")

    def test_import_baseline_before_design_and_missing_doc(self):
        source = self.base / "existing"
        source.mkdir()
        self.init("frontend", "--source", f"frontend=local:{source}")
        self.record("scope-approved")
        self.record("acceptance-criteria-approved")
        self.assertIn("imported-baseline-reviewed", self.record(vr.DESIGN_GATE, expect=1))
        self.call("baseline", "--by", "Fixture", "--evidence", "Reviewed")
        (self.mvp() / "System-Design.md").unlink()
        self.assertIn("Design review document missing", self.record(vr.DESIGN_GATE, expect=1))

    def test_change_control_reopens_mvp_and_preserves_docs(self):
        self.init()
        design = self.mvp() / "System-Design.md"
        before = design.read_bytes()
        self.finish()
        self.finish()
        self.call("return-mvp", "--by", "Owner", "--reason", "Requirement changed")
        st = vr.state(self.root)
        self.assertEqual(st["stage"], "mvp")
        self.assertTrue(all(v is None for stage in st["gates"].values() for v in stage.values()))
        self.assertIsNotNone(st["history"][-1]["invalidated_evidence"]["mvp"][vr.DESIGN_GATE])
        self.assertEqual(design.read_bytes(), before)
        for _ in vr.STAGES:
            self.finish()
        self.call("return-mvp", "--by", "Owner", "--reason", "Change", expect=1)

    def test_legacy_cycle_next_mvp_and_attach_preservation(self):
        self.init()
        cfg = vr.config_for(self.root)
        st = vr.state(self.root)
        del st["gates"]["mvp"][vr.DESIGN_GATE]
        (self.mvp() / "System-Design.md").unlink()
        (self.mvp() / "Traceability-Matrix.md").unlink()
        vr.save_state(self.root, cfg, st)
        for _ in vr.STAGES:
            self.finish()
        prior = vr.cycle_state(self.root, "0.1.0").read_bytes()
        self.call("next", "--version", "0.2.0")
        self.assertEqual(prior, vr.cycle_state(self.root, "0.1.0").read_bytes())
        self.assertIn(vr.DESIGN_GATE, vr.state(self.root)["gates"]["mvp"])
        design = self.mvp("0.2.0") / "System-Design.md"
        design.write_text("authored architecture")
        self.call("attach", "--role", "mcp", "--source", "new")
        self.assertEqual(design.read_text(), "authored architecture")
        self.assertIn("mcp-capabilities-approved", vr.state(self.root)["gates"]["mvp"])


if __name__ == "__main__":
    unittest.main()
