#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

import discord
from discord.ext import commands
from discord.abc import Messageable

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
    bot: commands.Bot,
    channel_id: int,
    author: str,
    question: str,
    session: LanguageModelSession,
) -> str:
    speaker = author

    channel = bot.get_channel(channel_id)
    if channel is None:
        channel = await bot.fetch_channel(channel_id)
    
    if not isinstance(channel, Messageable):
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
    return await session.respond(tools=[history_tool])
