#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import NamedTuple
from tagged_enum import TaggedEnum

from mcp import ClientSession, StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
from mcp.client.stdio import stdio_client


class HTTPConfiguration(NamedTuple):
    name: str
    url: str
    headers: dict[str, str] | None = None


class StdioConfiguration(NamedTuple):
    name: str
    command: str
    args: str
    env: dict[str, str]


class MCPClient:
    class Configuration(TaggedEnum):
        HTTP = HTTPConfiguration
        STDIO = StdioConfiguration

    def __init__(self, config: Configuration):
        self.__config = config
        self.__session: ClientSession | None = None


    async def start(self) -> None:
        ...

    async def close(self) -> None:
        ...