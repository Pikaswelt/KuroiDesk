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
        names = {t.name for t in tools.tools}
        assert {"inspect_desktop","act","screenshot"} <= names
        if sys.platform=="win32":
            assert {"workspace_status","start_workspace","return_to_user","window_controls","run_build"} <= names
            status = (await client.call_tool("workspace_status",{})).structuredContent
            started = (await client.call_tool("start_workspace",{"restore_apps":False})).structuredContent
            assert started["current"]==started["ai"]
            assert started["desktops"]==status["desktops"]+(status["ai"] is None)
        state = await client.call_tool("inspect_desktop",{})
        assert state.structuredContent["target"] == "second"
        response = await client.call_tool("act",{"actions":[{"op":"windows"}]})
        assert not response.isError
        image = await client.call_tool("screenshot",{})
        assert image.content[0].mimeType == "image/png"
        crop = await client.call_tool("screenshot",dict(x=20,y=15,width=80,height=50))
        assert Image.open(io.BytesIO(base64.b64decode(crop.content[0].data))).size == (80,50)
        if sys.platform=="win32" and status["ai"]!=status["current"]:
            restored = (await client.call_tool("return_to_user",{})).structuredContent
            assert restored["current"]==status["current"]
            assert (await client.call_tool("screenshot",{})).isError
        print("MCP roundtrip OK")


if __name__=="__main__":
    asyncio.run(run())
