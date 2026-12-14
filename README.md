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

Python 3.9+, no dependencies for the core auditor.

## Agent skill

Installable skill in [`skills/music-catalog-guard`](skills/music-catalog-guard/SKILL.md), compatible with agents that support the SKILL.md format. Optional MCP integration is documented in [`skills/music-catalog-guard/MCP.md`](skills/music-catalog-guard/MCP.md).

## Related tools

- [Music Catalog Toolkit](https://github.com/NeuroKai/music-catalog-toolkit): ISRC/UPC validation and catalog quality control.
- [Royalty Waterfall](https://github.com/NeuroKai/royalty-waterfall): deterministic royalty and recoupment modeling.

## Origin

This auditor was developed inside the Music Catalog Toolkit and extracted here as the canonical home for catalog migration auditing. The original skill remains available in the toolkit during the transition.

## License

MIT. See [LICENSE](LICENSE).
