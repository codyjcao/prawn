#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

import discord
from discord.ext import commands
from discord.abc import Messageable

from prawn.tools import FetchMessageHistoryTool
from prawn.sessions import LanguageModelSession

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.DiscordHistoricalMessageChannel import (
    DiscordHistoricalMessageChannel
)


async def summarize(
    interaction: discord.Interaction,
    timeframe: str | None,
    queue: asyncio.Queue[DiscordEvent]
) -> None:
    # Discord bot handler registration function
    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(timeframe)
    )
    await queue.put(event)


async def handle_summarize_command(
    bot: commands.Bot,
    channel_id: int,
    author: str,
    timeframe: str | None,
    session: LanguageModelSession,
) -> str:
    speaker = author or "`NO AUTHOR`"

    # Constructed per-invocation, not a shared singleton, since each
    # invocation has a different channel.
    channel = await bot.fetch_channel(channel_id)

    if not isinstance(channel, Messageable):
        return "Channel does not have message history."

    history_tool = FetchMessageHistoryTool(
        channel=DiscordHistoricalMessageChannel(channel)
    )
    timeframe = timeframe or (
        "not specified - use your judgment, default to the last "
        "hour or so"
    )

    await session.input(
        f"[{speaker}] Summarize recent activity in this channel. "
        f"Requested timeframe: {timeframe}. Call fetch_message_history "
        "with a duration/unit matching that timeframe, then summarize "
        "the messages. Keep it short."
    )
    response_text = await session.respond(tools=[history_tool])

    return response_text