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

    def test_repeated_leading_boms_before_quoted_header(self):
        text = '\"isrc\",upc,title\nUSRC12600001,036000291452,First Light\n'
        expected = [{"record": 1, "values": {
            "isrc": "USRC12600001", "upc": "036000291452", "title": "First Light",
        }}]
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "export.csv"
            for count in range(4):
                with self.subTest(bom_count=count):
                    path.write_text("\ufeff" * count + text, encoding="utf-8")
                    self.assertEqual(load(path), expected)

    def test_track_isrc_alias_on_either_side(self):
        source = SKILL / "examples" / "source.csv"
        original = source.read_text(encoding="utf-8")
        expected = compare(load(source), load(source))
        with tempfile.TemporaryDirectory() as work:
            alias = Path(work) / "alias.csv"
            for header in ("track_isrc", "TRACK_ISRC"):
                alias.write_text(original.replace("isrc,", header + ",", 1), encoding="utf-8")
                for left, right in ((alias, source), (source, alias)):
                    with self.subTest(header=header, lhs=left.name):
                        result = subprocess.run(
                            [sys.executable, str(SKILL / "scripts" / "catalog_guard.py"),
                             str(left), str(right)],
                            check=False, text=True, capture_output=True,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(json.loads(result.stdout), expected)

    def test_track_isrc_alias_is_exact_and_unambiguous(self):
        source = SKILL / "examples" / "source.csv"
        rows = source.read_text(encoding="utf-8").splitlines()
        with tempfile.TemporaryDirectory() as work:
            candidate = Path(work) / "candidate.csv"
            candidate.write_text(
                rows[0] + ",track_isrc\n" +
                "\n".join(row + "," + row.split(",", 1)[0] for row in rows[1:]) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "^Ambiguous column: isrc$"):
                load(candidate)
            candidate.write_text(
                "\n".join(rows).replace("isrc,", "track_isrc_extra,", 1) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "^Both ISRC and UPC/EAN columns are required$"):
                load(candidate)

    def test_album_match_does_not_hide_missing_single(self):
        examples = SKILL / "examples"
        source = load(examples / "shared-isrc.csv")
        target = load(examples / "target.csv")
        report = compare(source, target)
        self.assertEqual(report["status"], "review_required")
        self.assertEqual(report["counts"]["unchanged_observed"], 1)
        self.assertEqual(report["counts"]["missing_from_target"], 1)
        findings = {item["status"]: item for item in report["findings"]}
        missing = findings["missing_from_target"]
        self.assertEqual(missing["source_records"], [1])
        self.assertEqual(missing["target_records"], [])
        self.assertEqual(missing["details"]["same_isrc_other_release_candidates"], [1])
        self.assertEqual(findings["unchanged_observed"]["source_records"], [2])
        self.assertEqual(findings["unchanged_observed"]["target_records"], [1])
        restored = compare(source, list(reversed(source)))
        self.assertEqual(restored["status"], "no_observed_differences")
        self.assertEqual(restored["counts"]["unchanged_observed"], 2)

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
