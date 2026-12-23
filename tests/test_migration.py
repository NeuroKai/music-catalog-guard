"""Snapshot comparison contracts using invented records only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "music-catalog-guard"
sys.path.insert(0, str(SKILL / "scripts"))
from catalog_guard import compare, load
from isrc import is_valid_isrc
from upc import is_valid_ean13, is_valid_upc


class GuardianTests(unittest.TestCase):
    def setUp(self):
        self.row = load(SKILL / "examples" / "target.csv")[0]

    def changed(self, **fields):
        return {"record": 1, "values": dict(self.row["values"], **fields)}

    def test_isrc_case_and_barcode_padding(self):
        other = self.changed(isrc="us-rc1-26-00001", upc="0036000291452")
        report = compare([self.row], [other])
        self.assertEqual(report["status"], "no_observed_differences")
        self.assertEqual(report["counts"]["unchanged_observed"], 1)

    def test_non_ascii_before_case_conversion(self):
        for code in ("uſrc12600001", "ßRC12600001", "USRC1260000١"):
            with self.subTest(code=code):
                self.assertFalse(is_valid_isrc(code))
                report = compare([self.row], [self.changed(isrc=code)])
                self.assertEqual(report["counts"]["invalid_target"], 1)
                self.assertEqual(report["counts"]["missing_from_target"], 1)
                self.assertEqual(report["counts"]["unchanged_observed"], 0)

    def test_non_ascii_digits_do_not_raise_or_match(self):
        for digit in ("²", "٢"):
            self.assertFalse(is_valid_upc("03600029145" + digit))
            self.assertFalse(is_valid_ean13("003600029145" + digit))

    def test_unknown_metadata_and_duplicates_require_review(self):
        report = compare([self.row], [self.changed(version="")])
        self.assertEqual(report["findings"][0]["details"]["unobserved_fields"], ["version"])
        report = compare([self.row], [self.row, dict(self.row, record=2)])
        self.assertEqual(report["findings"][0]["status"], "ambiguous_occurrence")
        self.assertEqual(report["findings"][0]["target_records"], [1, 2])

    def test_cli_exit_codes_and_example_counts(self):
        def cli(source, target):
            return subprocess.run(
                [sys.executable, str(SKILL / "scripts" / "catalog_guard.py"), str(source), str(target)],
                check=False, text=True, capture_output=True,
            )
        source, target = [SKILL / "examples" / name for name in ("source.csv", "target.csv")]
        same = cli(source, source)
        self.assertEqual(same.returncode, 0, same.stderr)
        self.assertEqual(json.loads(same.stdout)["counts"]["unchanged_observed"], 2)
        result = cli(source, target)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        fixture = SKILL.parents[1] / "examples" / "expected-report.json"
        self.assertEqual(report, json.loads(fixture.read_text(encoding="utf-8")))
        self.assertEqual(report["status"], "review_required")
        self.assertEqual(report["counts"]["missing_from_target"], 1)
        self.assertEqual(report["counts"]["unchanged_observed"], 1)
        with tempfile.TemporaryDirectory() as work:
            broken = Path(work) / "bad.csv"
            broken.write_text("isrc,upc,barcode\nA,B,C\n", encoding="utf-8")
            result = cli(source, broken)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("Ambiguous column", result.stderr)
