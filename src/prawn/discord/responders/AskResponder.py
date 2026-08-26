#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AskResponder",)

from collections.abc import Mapping
from typing import Any

import discord
from discord.abc import Messageable

from prawn.primitives import LanguageModel, Responder, ResponderResult
from prawn.tools import MCPToolMap, FetchMessageHistoryTool
from prawn.discord.DiscordEvent import (
    AskMode,
    DiscordEvent
)
from prawn.discord.adapters import (
    DiscordHistoricalMessageChannel,
    MessageableChannelFetcher,
)
from prawn.discord.DiscordSessionFactory import DiscordSessionFactory
from prawn.discord.DiscordResponse import DiscordResponse

from .DiscordInvocation import DiscordInvocation


class AskResponder(Responder[DiscordEvent, DiscordResponse]):
    MODE_PROMPTS = {
        AskMode.LEAGUE_OF_LEGENDS: (
            "Utilize the tools provided to assist with League of Legends "
            "queries."
        ),
        AskMode.VALORANT: (
            "Utilize the tools provided to assist with Valorant queries."
        ),
    }

    def __init__(
        self,
        session_factory: DiscordSessionFactory,
        channel_fetcher: MessageableChannelFetcher,
        tool_maps: Mapping[AskMode, MCPToolMap],
    ):
        self.__session_factory = session_factory
        self.__channel_fetcher = channel_fetcher
        self.__tool_maps = tool_maps

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        match event.type:
            case event.EventType(
                kind=event.EventType.ASK,
                payload=request,
            ):
                pass
            case _:
                raise ValueError("AskResponder received a non-ASK event")

        invocation = DiscordInvocation.from_event(event)
        channel = await self.__fetch_channel(event.channel_id)
        session = self.__session_factory()
        mode = request.mode

        tool_map = self.__tool_maps.get(mode)
        prompt = AskResponder.MODE_PROMPTS.get(mode)
        if prompt is not None:
            await session.input(
                prompt,
                role=LanguageModel.ContextItem.Role.SYSTEM,
            )

        query_message = (
            f"[{invocation.author_name} ({invocation.author_id})] "
            f"{request.question}"
        )

        tools: list[LanguageModel.Tool] = []
        game_tool_names: frozenset[str] = frozenset()
        if tool_map is not None:
            game_tools = tool_map.tools
            tools.extend(game_tools)
            game_tool_names = frozenset(tool.name for tool in game_tools)

        history_tool: FetchMessageHistoryTool | None = None
        if channel is None:
            await session.input(query_message)
        else:
            history_tool = FetchMessageHistoryTool(
                DiscordHistoricalMessageChannel(channel)
            )
            tools.append(history_tool)
            await session.input(
                f"{query_message}\n\n"
                "If this references something discussed earlier in the "
                "channel, call fetch_message_history for relevant recent "
                "context before answering."
            )

        async def call_tool(
            name: str, args: dict[str, Any]
        ) -> LanguageModel.Tool.Result:
            if history_tool is not None and name == history_tool.name:
                return await history_tool.execute(args)
            if tool_map is not None and name in game_tool_names:
                return await tool_map(name, args)
            raise ValueError(f"{name} is not an available tool")

        response = await session.respond(
            tool_caller=call_tool if tools else None,
            tools=tools or None,
        )

        return ResponderResult(
            response=DiscordResponse(
                interaction=invocation.interaction,
                response_type=DiscordResponse.ResponseType.REPLY(response)
            )
        )

    async def __fetch_channel(self, channel_id: int) -> Messageable | None:
        try:
            return await self.__channel_fetcher.fetch(channel_id)
        except (ValueError, discord.DiscordException):
            return None
