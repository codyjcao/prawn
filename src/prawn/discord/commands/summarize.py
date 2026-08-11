#!/usr/bin/env python
# -*- coding: utf-8 -*-

import discord
from discord.abc import Messageable

from prawn.protocols import AsyncPuttable
from prawn.tools import FetchMessageHistoryTool
from prawn.sessions import LanguageModelSession

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.adapters import DiscordHistoricalMessageChannel


async def summarize(
    interaction: discord.Interaction,
    timeframe: str | None,
    queue: AsyncPuttable[DiscordEvent]
) -> None:
    # Discord bot handler registration function
    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(timeframe)
    )
    await queue.put(event)


async def respond_to_summarize_command(
    channel: Messageable,
    author: str,
    timeframe: str | None,
    session: LanguageModelSession,
) -> str:
    speaker = author or "`NO AUTHOR`"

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
    response_text = await session.respond(
        tool_caller=lambda _name, args: history_tool.execute(args),
        tools=[history_tool],
    )

    return response_text