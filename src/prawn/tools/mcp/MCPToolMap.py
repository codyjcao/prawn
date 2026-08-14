#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("MCPToolMap",)

from typing import Any, Callable, Collection, Iterable

from prawn.primitives import LanguageModel

from .MCPClient import MCPClient
from .MCPTool import MCPTool

Filter = Collection[str] | Callable[[str], bool]
Clients = MCPClient | Iterable[MCPClient]


class MCPToolMap:
    """A filtered, ready-to-use package of tools from one or more MCP
    servers. Build one with `from_clients`, then feed it straight into a
    LanguageModelSession: `session.respond(tool_caller=tool_map,
    tools=tool_map.tools)`."""

    def __init__(self, tools: Iterable[MCPTool]):
        self.__tool_map: dict[str, MCPTool] = {
            tool.name: tool for tool in tools
        }

    @classmethod
    async def from_clients(
        cls,
        clients: Clients,
        include: Filter | None = None,
        argument_description_overrides: (
            dict[str, dict[str, str]] | None
        ) = None,
    ) -> "MCPToolMap":
        if isinstance(clients, MCPClient):
            clients = (clients,)

        allowed = MCPToolMap.__predicate(include)
        overrides = argument_description_overrides or {}

        tools: list[MCPTool] = []
        for client in clients:
            try:
                for tool in await client.list_tools():
                    if allowed(tool.name):
                        tools.append(MCPTool(
                            client, tool, overrides.get(tool.name)
                        ))
            except Exception as e:
                raise RuntimeError(
                    f"Failed to list tools from MCP client {client.name!r}"
                ) from e

        return cls(tools)

    @property
    def tools(self) -> list[LanguageModel.Tool]:
        return list(self.__tool_map.values())

    async def __call__(
        self,
        name: str,
        args: dict[str, Any]
    ) -> LanguageModel.Tool.Result:
        tool = self.__tool_map.get(name, None)
        if tool is None:
            raise ValueError(f"{name} is not an available tool")

        return await tool.execute(args)

    @staticmethod
    def __predicate(include: Filter | None) -> Callable[[str], bool]:
        if include is None:
            return lambda _: True
        if callable(include):
            return include

        names = frozenset(include)
        return lambda name: name in names
