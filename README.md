<p align="center"><a href="https://github.com/NeuroKai"><img src="https://raw.githubusercontent.com/NeuroKai/NeuroKai/main/brand/social-catalog-guard.svg" alt="music-catalog-guard | NeuroKai" width="100%"></a></p>

# NeuroKai Catalog Continuity

Open-source music catalog migration auditor and AI agent skill. Compare catalog snapshots, detect metadata discrepancies and identify migration risks with reproducible evidence reports.

Part of [NeuroKai](https://github.com/NeuroKai): open intelligence for the music industry.

## What it does

- Compares a source and a target music catalog CSV snapshot.
- Normalizes ISRC and UPC/EAN identifiers without destroying leading zeros.
- Reports missing recordings, additional recordings, ambiguous occurrences and metadata divergences.
- Emits a structured JSON evidence report. Exit 0 means no observed differences, 1 means review required, 2 means input error.
- Read-only and local: no network access, no uploads, no credentials.

It does not guarantee stream preservation, ownership, DSP availability or takedown authorization. Findings are evidence for authorized human review.

## Quick start

```bash
python3 skills/music-catalog-guard/scripts/catalog_guard.py SOURCE.csv TARGET.csv
```

Try the synthetic examples:

```bash
python3 skills/music-catalog-guard/scripts/catalog_guard.py \
  skills/music-catalog-guard/examples/source.csv \
  skills/music-catalog-guard/examples/target.csv
```

The sample returns **exit 1** with one unchanged recording and one missing from the target. Compare the source with itself for **exit 0** and two unchanged recordings. Malformed input returns **exit 2** with a diagnostic on standard error.

Each snapshot needs one ISRC header (`isrc` or `track_isrc`) and one barcode header
(`upc`, `ean`, `barcode`, or `upc/ean`). Header names are case-insensitive.
Two headers for the same identifier are ambiguous even if the values agree.

The auditor matches a normalized ISRC and a zero-padded barcode. It checks ASCII identifiers before converting letters to uppercase. A 12-digit UPC and its 13-digit form with a leading zero match. Missing metadata still requires review.

[Expected JSON for the example](examples/expected-report.json) · [Verification runs](https://github.com/NeuroKai/music-catalog-guard/actions/workflows/ci.yml)

Python 3.9+, no dependencies for the core auditor. Run the regression suite from the repository root with `python3 -m unittest discover -s tests -v`.

## Is the single missing if the album track is still there?

The [source](skills/music-catalog-guard/examples/shared-isrc.csv) lists the same
recording twice, once as a single and once on an album. Both rows share the
title, artist and ISRC. The [target](skills/music-catalog-guard/examples/target.csv)
contains only the album track. Try this from the repository root.

```bash
python3 skills/music-catalog-guard/scripts/catalog_guard.py \
  skills/music-catalog-guard/examples/shared-isrc.csv \
  skills/music-catalog-guard/examples/target.csv
```

Expect exit 1 and `review_required`. Source record 2 matches target record 1.
Source record 1, the single, is `missing_from_target`. Its
`same_isrc_other_release_candidates: [1]` points to the album track in the
target. Record numbers start at 1 after the header.

Check the single's barcode in the destination delivery report before taking
any action. An album match alone cannot confirm delivery of the single.

## Agent skill

Installable skill in [`skills/music-catalog-guard`](skills/music-catalog-guard/SKILL.md), compatible with agents that support the SKILL.md format. Optional MCP integration is documented in [`skills/music-catalog-guard/MCP.md`](skills/music-catalog-guard/MCP.md).

## Related tools

- [Music Catalog Toolkit](https://github.com/NeuroKai/music-catalog-toolkit): ISRC/UPC validation and catalog quality control.
- [Royalty Waterfall](https://github.com/NeuroKai/royalty-waterfall): deterministic royalty and recoupment modeling.

## Origin

This auditor was developed inside the Music Catalog Toolkit and extracted here as the canonical home for catalog migration auditing. The original skill remains available in the toolkit during the transition.

## License

MIT. See [LICENSE](LICENSE).
