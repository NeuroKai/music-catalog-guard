"""Protocol-level integration smoke test; requires the optional MCP SDK."""
import asyncio
from mcp import Client
from mcp_server import mcp

async def main():
    async with Client(mcp) as client:
        result = await client.list_tools()
        assert {x.name for x in result.tools} == {"validate_music_identifiers","compare_catalog_snapshots"}
        value = await client.call_tool("validate_music_identifiers", {"isrc":"USRC12600001","upc":"036000291452"})
        data = value.structured_content
        assert data["isrc_format_valid"] and data["barcode_check_digit_valid"], data
        source = "isrc,upc,title,artist,release,version,track_number\nUSRC12600001,036000291452,A,A,R,Original,1\nUSRC12600002,036000291452,B,A,R,Original,2\n"
        target = source.splitlines()[0] + "\n" + source.splitlines()[1] + "\n"
        value = await client.call_tool("compare_catalog_snapshots", {"source_csv":source,"target_csv":target})
        data = value.structured_content
        assert data["counts"]["missing_from_target"] == 1, data
        value = await client.call_tool("compare_catalog_snapshots", {"source_csv":"x"*262145,"target_csv":target})
        assert value.structured_content["status"] == "input_error"
    print("MCP discovery, identifier validation, catalog comparison and input limits passed.")

if __name__ == "__main__":
    asyncio.run(main())
