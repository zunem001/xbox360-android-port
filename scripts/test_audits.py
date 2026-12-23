"""Synthetic package, dispatch and registration fixtures. Never open external files."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile

import apkcheck
import dispatch


class Audit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.apk = self.root / "sample.apk"
        self.reg = self.root / "reg.cpp"
        self.reg.write_text("reg->SetFunction(0x1000, sub_1000);\n"
                            "reg->SetFunction(0x1010, sub_1000);\n", encoding="utf-8")
        self.table = self.root / "targets.toml"
        self.table.write_text('[functions."1000"]\nsize = 16\n', encoding="utf-8")

    def build(self, machine=183, align=16384, padding=True, compressed=False, leak=False,
              segment=1, filesz=120):
        header = apkcheck.ELF.pack(b"\x7fELF\x02\x01\x01", 3, machine, 1, 0,
                                   64, 0, 0, 64, 56, 1, 0, 0, 0)
        data = header + apkcheck.PH.pack(segment, 5, 0, 0, 0, filesz, 4096, align)
        with zipfile.ZipFile(self.apk, "w") as archive:
            name = "lib/arm64-v8a/libtiny.so"
            info = zipfile.ZipInfo(name)
            if padding:
                info.extra = bytes(16384 - apkcheck.LOCAL.size - len(name))
            info.compress_type = zipfile.ZIP_DEFLATED if compressed else zipfile.ZIP_STORED
            archive.writestr(info, data)
            archive.writestr("AndroidManifest.xml", b"fixture")
            if leak:
                archive.writestr("assets/private.xex", b"fixture")

    def test_alignment_and_abi(self):
        self.build()
        data = apkcheck.inspect_apk(self.apk, "arm64-v8a", ["libtiny.so"])
        self.assertTrue(data["ok"], data["errors"])
        self.assertEqual(data["libraries"][0]["zip_offset"], 16384)
        self.assertEqual(data["sha256"], hashlib.sha256(self.apk.read_bytes()).hexdigest())
        self.assertFalse(apkcheck.inspect_apk(self.apk, "x86_64")["ok"])

    def test_compressed_requires_review(self):
        self.build(compressed=True, padding=False)
        data = apkcheck.inspect_apk(self.apk, "arm64-v8a")
        self.assertTrue(data["ok"])
        self.assertEqual(len(data["warnings"]), 1)

    def test_invalid_packages(self):
        for args in (dict(machine=62), dict(align=4096), dict(padding=False), dict(leak=True),
                     dict(segment=0), dict(filesz=130)):
            with self.subTest(**args):
                self.build(**args)
                self.assertFalse(apkcheck.inspect_apk(self.apk, "arm64-v8a")["ok"])

    def test_required_dependency(self):
        self.build()
        report = apkcheck.inspect_apk(self.apk, "arm64-v8a", ["libmissing.so"])
        self.assertIn("missing lib/arm64-v8a/libmissing.so", report["errors"])

    def test_page_scope(self):
        self.build(align=4096)
        self.assertTrue(apkcheck.inspect_apk(self.apk, "arm64-v8a", page=4096)["ok"])

    def test_distinct_and_interior(self):
        report = dispatch.audit([self.reg], [self.table], ["0x1004", "1010", "2000"])
        self.assertEqual(report["registered_addresses"], 2)
        self.assertEqual(report["distinct_symbols"], 1)
        self.assertEqual(report["missing"], [
            {"guest_va": "0x00001004", "inside_reviewed_range": "0x00001000"},
            {"guest_va": "0x00002000"}])

    def test_overlap_and_alignment(self):
        with self.assertRaises(ValueError):
            dispatch.ranges([self.table, self.table])
        for va in ("1001", "100000000", "invalid"):
            with self.assertRaises(ValueError):
                dispatch.audit([self.reg], targets=[va])
        for size in ("3", "0", "0x100000000", "true"):
            self.table.write_text('[functions."1000"]\nsize = ' + size, encoding="utf-8")
            with self.assertRaises(ValueError):
                dispatch.ranges([self.table])

    def test_reject_unknown_syntax_or_conflicts(self):
        for line in ("reg->SetFunction(0x1000, other);", "SetFunction(new_format);", ""):
            if not line:
                self.reg.write_text("// empty", encoding="utf-8")
            else:
                self.reg.write_text("reg->SetFunction(0x1000, foo);\n" + line, encoding="utf-8")
            with self.assertRaises(ValueError):
                dispatch.audit([self.reg])


if __name__ == "__main__":
    unittest.main()
