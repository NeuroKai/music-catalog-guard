# Optional MCP integration

The core skill requires only Python 3.9+. The local MCP adapter uses Python 3.11+ and the official Python MCP SDK 2.x. Review dependencies and create an isolated environment:

```sh
python3 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r requirements-mcp.txt
.venv-mcp/bin/python scripts/test_mcp.py
```

Configure an MCP-capable desktop client to launch the absolute path to the virtual environment Python with the absolute path to `scripts/mcp_server.py` as its only argument. The default transport is stdio; no HTTP listener, credentials, writes to catalogs or external APIs. The server accepts CSV text, not arbitrary filesystem paths. The host may transmit tool inputs to its model provider: do not send private catalogs without authorization. Use the local CLI for larger files and full reports.

Tools: validate_music_identifiers; compare_catalog_snapshots. No assignment, ownership, platform acceptance, delivery or takedown approval is verified. Maximum 256 KiB and 2,000 rows per snapshot; returned findings are limited to 100. Synthetic integration tests and benchmark are in CI.

```sh
python3 scripts/benchmark.py --size 1000
python3 scripts/benchmark.py --size 10000
```

The benchmark checks deterministic expected counts; elapsed seconds are environment-specific, not a model accuracy or performance guarantee. No external benchmark validation is claimed.
