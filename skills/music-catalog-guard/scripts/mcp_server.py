"""Optional read-only local MCP server for music catalog checks (SDK 2.x)."""
import csv
import tempfile
from typing import Any
from pathlib import Path
from mcp.server import MCPServer
from catalog_guard import compare, load
from isrc import normalize_isrc
from upc import is_valid_upc, is_valid_ean13

mcp = MCPServer("NeuroKai Music Catalog Guard")
MAX_BYTES = 256 * 1024
MAX_ROWS = 2000
MAX_FINDINGS = 100

@mcp.tool(structured_output=True)
def validate_music_identifiers(isrc: str, upc: str) -> dict[str, Any]:
    """Check ISRC format and UPC-A/EAN-13 check digit; not registration or ownership."""
    canonical = None
    if len(isrc) <= 64:
        try:
            value = normalize_isrc(isrc)
            if value.isascii():
                canonical = value
        except ValueError:
            pass
    barcode = upc.strip()
    valid = len(barcode) <= 13 and barcode.isascii() and barcode.isdigit() and (is_valid_upc(barcode) or is_valid_ean13(barcode))
    return {"isrc_format_valid": canonical is not None, "normalized_isrc": canonical,
            "barcode_check_digit_valid": valid, "normalized_gtin": barcode.zfill(14) if valid else None,
            "limitation": "Format checks only; no ownership, assignment or delivery verification."}

@mcp.tool(structured_output=True)
def compare_catalog_snapshots(source_csv: str, target_csv: str) -> dict[str, Any]:
    """Compare two CSV texts locally. Read-only evidence, never delivery or takedown approval. Use synthetic data unless authorized."""
    if any(len(x.encode("utf-8")) > MAX_BYTES for x in (source_csv, target_csv)):
        return {"status": "input_error", "message": "Each CSV must be at most 256 KiB; use the local CLI for larger files."}
    try:
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/"source.csv", Path(d)/"target.csv"
            a.write_text(source_csv, encoding="utf-8")
            b.write_text(target_csv, encoding="utf-8")
            source, target = load(a), load(b)
            if len(source) > MAX_ROWS or len(target) > MAX_ROWS:
                return {"status":"input_error","message":"Limit is 2000 records per snapshot; use the local CLI."}
            report = compare(source, target)
    except (OSError, ValueError, UnicodeError, csv.Error):
        return {"status":"input_error","message":"Invalid CSV or missing required identifier columns."}
    report["total_findings"] = len(report["findings"])
    report["findings"] = report["findings"][:MAX_FINDINGS]
    report["findings_truncated"] = report["total_findings"] > MAX_FINDINGS
    for finding in report["findings"]:
        details = finding["details"]
        if "same_isrc_other_release_candidates" in details:
            candidates = details["same_isrc_other_release_candidates"]
            details["candidate_count"] = len(candidates)
            details["same_isrc_other_release_candidates"] = candidates[:20]
    return report

if __name__ == "__main__":
    mcp.run()
