#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

import discord

from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent
from prawn.tools import FetchMessageHistoryTool

from prawn.discord.DiscordHistoricalMessageChannel import (
    DiscordHistoricalMessageChannel,
)

async def ask(
    interaction: discord.Interaction,
    question: str,
    queue: asyncio.Queue[DiscordEvent]
) -> None:
    # For Discord bot registration
    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION(question)
    )
    await queue.put(event)


async def handle_ask_command(
    channel: DiscordHistoricalMessageChannel,
    author: str,
    question: str,
    session: LanguageModelSession,
) -> str:
    speaker = author

    history_tool = FetchMessageHistoryTool(channel)

    await session.input(
        f"[{speaker}] {question}\n\n"
        "If this references something discussed earlier in the "
        "channel, call fetch_message_history for relevant recent "
        "context before answering."
    )
    return await session.respond(tools=[history_tool])
