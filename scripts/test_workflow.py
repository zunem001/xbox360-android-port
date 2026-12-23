"""State transitions, evidence boundaries, failure logging and Android layer handling."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import framebench
import port
import probe
import runbook


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run_dir = self.root / "spaces in run"
        runbook.initialize(self.run_dir, "Test", "rev", "arm64-v8a", "package", "boot")
        self.proof = self.run_dir / "proof"
        for name in ("package", "boot", "integrity"):
            (self.proof / name).write_text(name, encoding="utf-8")
        self.image = self.root / "original/image.xex"
        self.image.parent.mkdir()
        self.image.write_bytes(b"synthetic test data")
        self.cfg = port.manifest("sample", self.image, self.root / "attempt", "0.10.0")

    def mark(self, stage, state="pass"):
        runbook.mark(self.run_dir, stage, state, ["proof/" + stage], "synthetic observation")

    def test_scoped_run_and_rollback(self):
        for stage in ("package", "boot", "integrity"):
            self.mark(stage)
        self.assertTrue(runbook.inspect(self.run_dir)["complete"])
        self.mark("package", "blocked")
        result = runbook.inspect(self.run_dir)
        self.assertEqual(result["events"], 4)
        self.assertEqual([x["state"] for x in result["checks"]], ["blocked", "pending", "pending"])
        self.mark("package")
        self.assertEqual(runbook.inspect(self.run_dir)["next"], "boot")

    def test_stale_evidence(self):
        self.mark("package")
        self.mark("boot")
        p = self.proof / "package"
        p.write_text("changed", encoding="utf-8")
        self.assertEqual([r["state"] for r in runbook.inspect(self.run_dir)["checks"]],
                         ["stale", "unverified", "pending"])
        p.unlink()
        self.assertEqual(runbook.inspect(self.run_dir)["next"], "package")
        with self.assertRaises(ValueError):
            self.mark("integrity")

    def test_reject_bad_evidence(self):
        (self.proof / "zero").touch()
        for path in ("../run.json", "proof/../run.json", "proof/zero", str(self.proof / "boot")):
            with self.assertRaises(ValueError):
                runbook.mark(self.run_dir, "package", "pass", [path], "example")
        with self.assertRaises(ValueError):
            self.mark("boot")
        with self.assertRaises(FileExistsError):
            runbook.initialize(self.run_dir, "Test", "rev", "arm64-v8a")

    def test_detect_history_edit(self):
        self.mark("package")
        self.mark("boot")
        event = self.run_dir / "history/000001.json"
        event.write_bytes(event.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            runbook.inspect(self.run_dir)

    def test_fixture_cannot_sign_off(self):
        r = self.root / "practice"
        runbook.initialize(r, "Sample", "1", "x86_64", "boot", "boot", fixture=True)
        (r / "proof/test").write_bytes(b"synthetic")
        for stage in ("boot", "integrity"):
            runbook.mark(r, stage, "pass", ["proof/test"], "fixture")
        self.assertFalse(runbook.inspect(r)["complete"])

    def test_demo(self):
        out = io.StringIO()
        with redirect_stdout(out):
            runbook.demo(self.root / "demo")
        self.assertIn("0.50x", out.getvalue())
        self.assertIn("detected changed trace", out.getvalue())

    def test_ppc_programs_and_refusal_to_overwrite(self):
        trial = self.root / "probe"
        probe.prepare(trial)
        self.assertEqual((trial / "in/step.bin").read_bytes().hex(), "3864000b4e800020")
        self.assertEqual((trial / "in/word.bin").read_bytes().hex(), "80640000906400084e800020")
        with self.assertRaises(FileExistsError):
            probe.prepare(trial)
        with self.assertRaises(OSError):
            probe.verify(trial / "out")

    def test_sdk_omitted_a_program(self):
        out = self.root / "out"
        out.mkdir()
        (out / "ppc_config.h").write_text("config")
        (out / "ppc_test_decls.h").write_text("step_82010000")
        (out / "step.functions.cpp").write_text("DEFINE_REX_FUNC(")
        (out / "step.cases.cpp").write_text('TEST_CASE("test_step")')
        with self.assertRaisesRegex(ValueError, "word_82010000"):
            probe.verify(out)

    def test_review_includes(self):
        inc = self.cfg.parent / "table.toml"
        inc.write_text('[functions."1000"]\nsize = 8', encoding="utf-8")
        self.cfg.write_text(self.cfg.read_text().replace("[]", '["table.toml"]'))
        self.assertEqual(port.review(self.cfg)[1], [inc.resolve()])
        inc.write_text('[entrypoint]\nout_directory_path = ".."', encoding="utf-8")
        with self.assertRaises(ValueError):
            port.review(self.cfg)
        self.assertFalse((self.cfg.parent / "evidence").exists())

    def test_guard_output_and_manifest_extensions(self):
        baseline = self.cfg.read_text()
        for name in ("../escape", "evidence/files", "a/../tmp", "/outside"):
            self.cfg.write_text(baseline.replace("generated/default", name))
            with self.assertRaises(ValueError):
                port.review(self.cfg)
        self.cfg.write_text(baseline + "\n[unexpected]\n")
        with self.assertRaises(ValueError):
            port.review(self.cfg)

    def test_fail_if_tool_changes_inputs(self):
        def simulate(*args, **kwargs):
            self.image.write_bytes(b"changed by fixture")
            return port.subprocess.CompletedProcess([], 0)
        with patch.object(port.subprocess, "run", side_effect=simulate), redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                port.run(Path(sys.executable), self.cfg)
        result = json.loads((self.cfg.parent / "evidence/result.json").read_bytes())
        self.assertEqual(result["changed"], ["image.xex"])

    def test_link_refusal(self):
        p = self.image.parent / "link"
        try:
            p.symlink_to(self.image)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(ValueError):
            port.snapshot(self.image.parent)

    def test_layer_format(self):
        name = "abc SurfaceView[org.example/Game](BLAST)#17"
        lines = [f"RequestedLayerState{{{name} parentId=16 z=1}}", "Simple Layer#2"]
        self.assertEqual(list(framebench.layer_names(lines)), [name, "Simple Layer#2"])
        with self.assertRaises(ValueError):
            framebench.capture(lambda _: [name, name], name, 5, 0.4)

    def test_overlap_and_pending(self):
        raw = ["16666667", "0 0 0", "1 20 1", f"2 {framebench.MAX_NS} 2", "1 20 1", "1 10 1"]
        records = framebench.sf_times(raw)
        self.assertEqual(records, [10, 20])
        framebench.join_snapshot(records, [20, 30, 40])
        self.assertEqual(records, [10, 20, 30, 40])
        with self.assertRaises(ValueError):
            framebench.join_snapshot(records, [50, 60])


if __name__ == "__main__":
    unittest.main()
