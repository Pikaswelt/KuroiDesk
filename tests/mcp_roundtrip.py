"""Run from the repository root with the optional MCP extra installed."""
import asyncio
import base64
import io
from PIL import Image
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run():
    config = StdioServerParameters(command=sys.executable,
        args=["-m","kuroi.mcp_server","--target","second"])
    async with stdio_client(config) as (rx,tx), ClientSession(rx,tx) as client:
        await client.initialize()
        tools = await client.list_tools()
        assert {t.name for t in tools.tools} == {"inspect_desktop","act","screenshot"}
        state = await client.call_tool("inspect_desktop",{})
        assert state.structuredContent["target"] == "second"
        response = await client.call_tool("act",{"actions":[{"op":"move","x":410,"y":250}]})
        assert not response.isError
        image = await client.call_tool("screenshot",{})
        assert image.content[0].mimeType == "image/png"
        crop = await client.call_tool("screenshot",dict(x=20,y=15,width=80,height=50))
        assert Image.open(io.BytesIO(base64.b64decode(crop.content[0].data))).size == (80,50)
        print("MCP roundtrip OK")


if __name__=="__main__":
    asyncio.run(run())
