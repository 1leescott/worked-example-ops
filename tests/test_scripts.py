"""Tests for the Worked Example ops scripts. Run: python3 -m unittest discover -s tests -v"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
EX = os.path.join(ROOT, "examples")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


qa_captions = load("qa_captions")
qa_overlap = load("qa_overlap")


class CaptionRules(unittest.TestCase):
    def test_good_caption_passes(self):
        ok, res = qa_captions.check(os.path.join(EX, "captions", "status-update-card.txt"), dict(qa_captions.DEFAULT_RULES),
                                    os.path.join(EX, "captions", "before"))
        self.assertTrue(ok, res)

    def test_bad_caption_fails_expected_rules(self):
        ok, res = qa_captions.check(os.path.join(EX, "captions", "needs-fixes.txt"), dict(qa_captions.DEFAULT_RULES))
        self.assertFalse(ok)
        for key in ("exact_hashtags", "no_link_in_bio", "no_product_price", "disclosure_present"):
            self.assertFalse(res[key], key)

    def test_cli_exit_codes(self):
        good = subprocess.run([sys.executable, os.path.join(SCRIPTS, "qa_captions.py"),
                               os.path.join(EX, "captions", "status-update-card.txt")], capture_output=True, text=True)
        bad = subprocess.run([sys.executable, os.path.join(SCRIPTS, "qa_captions.py"),
                              os.path.join(EX, "captions", "needs-fixes.txt")], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stdout)
        self.assertEqual(bad.returncode, 1, bad.stdout)


class Overlap(unittest.TestCase):
    def test_grams(self):
        self.assertEqual(qa_overlap.grams(["a", "b", "c"], 2), {("a", "b"), ("b", "c")})

    def test_identical_files_overlap(self):
        p = os.path.join(EX, "sample-pack", "scenarios", "s01-status-update", "input.txt")
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "qa_overlap.py"), p, "--ref", p, "--n", "4"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("overlaps (excluding boilerplate): 0", r.stdout)


@unittest.skipUnless(shutil.which("google-chrome") or shutil.which("chromium"), "Chrome/Chromium not installed")
class BuildPack(unittest.TestCase):
    def test_build_and_verify(self):
        try:
            import markdown, pymupdf  # noqa: F401
        except ImportError:
            self.skipTest("markdown or pymupdf not installed")
        with tempfile.TemporaryDirectory() as d:
            b = subprocess.run([sys.executable, os.path.join(SCRIPTS, "build_pack.py"), os.path.join(EX, "sample-pack"), "--out", d],
                               capture_output=True, text=True)
            self.assertEqual(b.returncode, 0, b.stdout + b.stderr)
            q = subprocess.run([sys.executable, os.path.join(SCRIPTS, "qa_pdf.py"), os.path.join(d, "Sample-Prompt-Pack.pdf"),
                                "--sources", os.path.join(EX, "sample-pack"), "--zip", os.path.join(d, "Sample-Prompt-Pack.zip")],
                               capture_output=True, text=True)
            self.assertEqual(q.returncode, 0, q.stdout + q.stderr)


class BuildSheet(unittest.TestCase):
    def test_sheet(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "sheet.xlsx")
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "build_sheet.py"), os.path.join(EX, "test-sheet", "workflows.json"),
                                "--out", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            wb = openpyxl.load_workbook(out)
            self.assertEqual(wb.sheetnames, ["Instructions", "Test sheet", "Criteria"])
            self.assertEqual(wb["Test sheet"].max_row, 3)


if __name__ == "__main__":
    unittest.main()
