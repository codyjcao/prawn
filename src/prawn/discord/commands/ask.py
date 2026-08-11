#!/usr/bin/env python
# -*- coding: utf-8 -*-

import discord
from discord.abc import Messageable

from prawn.protocols import AsyncPuttable
from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent
from prawn.tools import FetchMessageHistoryTool

from prawn.discord.adapters import DiscordHistoricalMessageChannel


async def ask(
    interaction: discord.Interaction,
    question: str,
    queue: AsyncPuttable[DiscordEvent]
) -> None:
    # For Discord bot registration
    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION(question)
    )
    await queue.put(event)


async def respond_to_ask_command(
    channel: Messageable | None,
    author: str,
    question: str,
    session: LanguageModelSession,
) -> str:
    speaker = author

    if channel is None:
        await session.input(f"[{speaker}] {question}\n")
        return await session.respond()

    history_tool = FetchMessageHistoryTool(
        DiscordHistoricalMessageChannel(channel)
    )
    await session.input(
        f"[{speaker}] {question}\n\n"
        "If this references something discussed earlier in the "
        "channel, call fetch_message_history for relevant recent "
        "context before answering."
    )
    return await session.respond(
        tool_caller=lambda _name, args: history_tool.execute(args),
        tools=[history_tool],
    )
