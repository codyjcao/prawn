#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import os

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    riot_api_key = os.environ.get("RIOT_API_KEY")
    if not riot_api_key:
        raise RuntimeError("RIOT_API_KEY is not set")

    server = StdioServerParameters(
        command="uvx",
        args=[
            "--with",
            "mcp[cli]==1.29.0",
            "league-mcp",
            "--transport",
            "stdio",
        ],
        env={**os.environ, "RIOT_API_KEY": riot_api_key},
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()

            for tool in result.tools[:1]:
                print(type(tool))
                print(tool)


if __name__ == "__main__":
    asyncio.run(main())