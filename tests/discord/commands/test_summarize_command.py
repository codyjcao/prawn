#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.commands.SummarizeCommandBuilder import SummarizeCommandBuilder
from tests.conftest import make_discord_interaction, make_slash_command


async def test_summarize_entry_enqueues_timeframe():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    summarize = make_slash_command(
        SummarizeCommandBuilder, "summarize", queue
    )

    await summarize(interaction, "2 hours")

    interaction.response.defer.assert_awaited_once()
    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.SUMMARIZE_TIMEFRAME
    assert event.type.payload == "2 hours"
