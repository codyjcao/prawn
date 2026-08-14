#!/usr/bin/env python
# -*- coding: utf-8 -*-

import discord
from discord.abc import Messageable
from typing import Any

from prawn.primitives import LanguageModel
from prawn.protocols import AsyncPuttable
from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import AskMode, AskRequest, DiscordEvent
from prawn.tools import FetchMessageHistoryTool, MCPToolMap

from prawn.discord.adapters import DiscordHistoricalMessageChannel


async def ask(
    interaction: discord.Interaction,
    question: str,
    mode: AskMode,
    queue: AsyncPuttable[DiscordEvent]
) -> None:
    # For Discord bot registration
    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(AskRequest(question, mode))
    )
    await queue.put(event)


async def respond_to_ask_command(
    channel: Messageable | None,
    author_id: int,
    author: str,
    request: AskRequest,
    session: LanguageModelSession,
    tool_map: MCPToolMap | None = None,
) -> str:
    prompt = MODE_PROMPTS.get(request.mode)
    if prompt is not None:
        await session.input(
            prompt,
            role=LanguageModel.ContextItem.Role.SYSTEM,
        )

    query_message = f"[{author} ({author_id})] {request.question}"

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

    return await session.respond(
        tool_caller=call_tool if tools else None,
        tools=tools or None,
    )


MODE_PROMPTS = {
    AskMode.LEAGUE_OF_LEGENDS: (
        "Utilize the tools provided to assist with League of Legends "
        "queries."
    ),
    AskMode.VALORANT: (
        "Utilize the tools provided to assist with Valorant queries."
    ),
}
