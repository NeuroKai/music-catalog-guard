"""Local, read-only catalog migration snapshot comparison. Python 3.9+."""
import argparse
import csv
import json
import sys
import unicodedata
from collections import defaultdict
from isrc import normalize_isrc
from upc import is_valid_upc, is_valid_ean13

FIELDS = ("title", "artist", "release", "version", "track_number")
ALIASES = {"isrc": ("isrc", "track_isrc"), "upc": ("upc", "ean", "barcode", "upc/ean"),
           "title": ("title", "track", "track title"), "artist": ("artist", "track artist"),
           "release": ("release", "album", "release title"), "version": ("version",),
           "track_number": ("track_number", "track number", "track no")}

def norm(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())

def load(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        start = f.tell()
        while f.read(1) == "\ufeff":
            start = f.tell()
        # Remove repeated leading BOMs before CSV parsing, including before a quoted header.
        f.seek(start)
        sample = f.read(8192)
        f.seek(start)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(f, dialect=dialect, strict=True)
        names = reader.fieldnames or []
        if len(set(norm(x) for x in names)) != len(names):
            raise ValueError("Duplicate CSV headers")
        mapping = {}
        for key, aliases in ALIASES.items():
            matches = [x for x in names if norm(x) in aliases]
            if len(matches) > 1:
                raise ValueError("Ambiguous column: " + key)
            if matches:
                mapping[key] = matches[0]
        if not {"isrc", "upc"} <= mapping.keys():
            raise ValueError("Both ISRC and UPC/EAN columns are required")
        rows = []
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("Malformed CSV record near line " + str(reader.line_num))
            values = {key: row[col].strip() for key, col in mapping.items()}
            rows.append({"record": len(rows)+1, "values": values})
        if not rows:
            raise ValueError("Empty catalog snapshot")
        return rows

def key(row):
    v = row["values"]
    try:
        code = normalize_isrc(v.get("isrc", ""))
        if not code.isascii():
            return None
    except ValueError:
        return None
    upc = v.get("upc", "")
    if not upc.isascii() or not (is_valid_upc(upc) or is_valid_ean13(upc)):
        return None
    # UPC-A and EAN-13 with leading zero are equivalent GTINs.
    return code, upc.zfill(14)

def compare(source, target):
    groups = [defaultdict(list), defaultdict(list)]
    findings = []
    counts = {"unchanged_observed": 0, "metadata_review": 0, "missing_from_target": 0,
              "target_only": 0, "ambiguous_source": 0, "ambiguous_target": 0,
              "invalid_source": 0, "invalid_target": 0}
    def emit(status, a=(), b=(), details=None):
        findings.append({"status": status, "source_records": [r["record"] for r in a],
                         "target_records": [r["record"] for r in b], "details": details or {}})
    for side, rows in enumerate((source, target)):
        for row in rows:
            k = key(row)
            if k is None:
                status = "invalid_source" if side == 0 else "invalid_target"
                counts[status] += 1
                emit(status, [row] if side == 0 else [], [row] if side == 1 else [])
            else:
                groups[side][k].append(row)
    a, b = groups
    target_by_isrc = defaultdict(list)
    for k, rows in b.items():
        target_by_isrc[k[0]].extend(r['record'] for r in rows)
    for k in sorted(a.keys() | b.keys()):
        x, y = a.get(k, []), b.get(k, [])
        if len(x) > 1 or len(y) > 1:
            counts["ambiguous_source"] += len(x)
            counts["ambiguous_target"] += len(y)
            emit("ambiguous_occurrence", x, y)
        elif not y:
            counts["missing_from_target"] += 1
            candidates = target_by_isrc[k[0]]
            emit("missing_from_target", x, details={"same_isrc_other_release_candidates": candidates})
        elif not x:
            counts["target_only"] += 1
            emit("target_only", b=y)
        else:
            av, bv = x[0]["values"], y[0]["values"]
            changed = [f for f in FIELDS if av.get(f) and bv.get(f) and norm(av[f]) != norm(bv[f])]
            unknown = [f for f in FIELDS if not av.get(f) or not bv.get(f)]
            status = "metadata_review" if changed or unknown else "unchanged_observed"
            counts[status] += 1
            emit(status, x, y, {"different_fields": changed, "unobserved_fields": unknown})
    review = any(v for k, v in counts.items() if k != "unchanged_observed")
    return {"schema_version": "0.1", "source_records": len(source), "target_records": len(target),
            "counts": counts, "status": "review_required" if review else "no_observed_differences",
            "findings": findings, "limitations": ["Snapshot comparison only; no DSP delivery, availability, ownership, stream continuity or takedown readiness is verified.", "Matching identifiers are not proof of recording identity. Review evidence with authorized humans."]}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("target")
    args = p.parse_args(argv)
    try:
        report = compare(load(args.source), load(args.target))
    except (OSError, ValueError, UnicodeError, csv.Error) as exc:
        print("Input error: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report["status"] == "review_required")

if __name__ == "__main__":
    sys.exit(main())
