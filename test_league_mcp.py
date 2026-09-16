#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.tools.mcp import MCPClient, HTTPConfiguration


async def main() -> None:
    config = HTTPConfiguration("https://mcp-api.op.gg/mcp")
    client = MCPClient(
        config=MCPClient.Configuration.HTTP(config),
        name="OPGG",
    )

    await client.start()
    tool_list = await client.list_tools()

    print(f"Tool list from {client.name}")
    for i, tool in enumerate(tool_list[27:]):
        print(f"{i+1}. {tool.name}: {tool.inputSchema}")

    await client.close()


if __name__ == "__main__":
    asyncio.run(main())