#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("MCPClient", "HTTPConfiguration", "StdioConfiguration")

from typing import NamedTuple, Any, Self
from contextlib import AsyncExitStack

from tagged_enum import TaggedEnum

from mcp.client.streamable_http import streamable_http_client
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import (
    CallToolResult,
    CallToolRequest,
    CallToolRequestParams,
    ClientRequest,
    Tool,
)


class HTTPConfiguration(NamedTuple):
    url: str
    headers: dict[str, str] | None = None


class StdioConfiguration(NamedTuple):
    command: str
    args: str
    env: dict[str, str]


class MCPClient:
    class Configuration(TaggedEnum):
        HTTP = HTTPConfiguration
        STDIO = StdioConfiguration

    def __init__(self, config: Configuration, name: str):
        self.__config = config
        self.__name = name
        self.__session: ClientSession | None = None
        self.__exit_stack: AsyncExitStack | None = None

    @property
    def name(self) -> str:
        return self.__name

    async def start(self) -> None:
        if self.__session is not None:
            return

        exit_stack = AsyncExitStack()

        try:
            match self.__config:
                case self.Configuration(
                    kind=self.Configuration.STDIO,
                    payload=config
                ):
                    server_params = StdioServerParameters(
                        command=config.command,
                        args=config.args,
                        env=config.env,
                    )

                    read, write = await exit_stack.enter_async_context(
                        stdio_client(server_params)
                    )

                case self.Configuration(
                    kind=self.Configuration.HTTP,
                    payload=config
                ):
                    read, write, _ = await exit_stack.enter_async_context(
                        streamable_http_client(config.url)
                    )
                case _:
                    raise ValueError("Invalid MCPClient Configuration")
        except Exception:
            await exit_stack.aclose()
            raise

        session = await exit_stack.enter_async_context(
            ClientSession(read, write)
        )

        await session.initialize()

        self.__exit_stack = exit_stack
        self.__session = session

    async def close(self) -> None:
        if self.__exit_stack is None:
            return

        await self.__exit_stack.aclose()
        self.__exit_stack = None
        self.__session = None

    async def __aenter__(self) -> Self:
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any]
    ) -> CallToolResult:
        # Not using ClientSession.call_tool() directly: it validates
        # structuredContent against the tool's outputSchema and raises if
        # the server advertised a schema but didn't honor it (seen from
        # OPGG's MCP server). We only ever read `.content`, so skip that
        # validation by sending the request ourselves.
        session = self.__require_session()
        return await session.send_request(
            ClientRequest(
                CallToolRequest(
                    params=CallToolRequestParams(
                        name=name, arguments=arguments
                    )
                )
            ),
            CallToolResult,
        )

    async def list_tools(self) -> list[Tool]:
        session = self.__require_session()
        result = await session.list_tools()
        return result.tools

    def __require_session(self) -> ClientSession:
        if self.__session is None:
            raise RuntimeError("MCP client hasn't been started")

        return self.__session
