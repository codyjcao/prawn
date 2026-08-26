#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import MagicMock

import discord

from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest
from prawn.discord.commands.ScheduleCommandBuilder import (
    ScheduleCommandBuilder,
)
from tests.conftest import (
    make_discord_interaction,
    make_slash_command,
)


def make_schedule_command(queue):
    return make_slash_command(ScheduleCommandBuilder, "schedule", queue)


async def test_schedule_entry_rejects_neither_channel_nor_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", None, None, None,
    )

    assert queue.empty()


async def test_schedule_entry_rejects_both_channel_and_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    voice_channel = MagicMock(spec=discord.VoiceChannel)
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", voice_channel,
        "the treehouse", None
    )

    assert queue.empty()


async def test_schedule_entry_enqueues_with_voice_channel():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    voice_channel = MagicMock(spec=discord.VoiceChannel)
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", voice_channel,
        None, None
    )

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.SCHEDULE
    location = event.type.payload.location
    assert location.kind is ScheduleRequest.Location.VOICE
    assert location.payload is voice_channel


async def test_schedule_entry_enqueues_with_stage_channel():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    stage_channel = MagicMock(spec=discord.StageChannel)
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", stage_channel,
        None, None
    )

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.SCHEDULE
    location = event.type.payload.location
    assert location.kind is ScheduleRequest.Location.STAGE
    assert location.payload is stage_channel


async def test_schedule_entry_enqueues_with_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", None,
        "the treehouse", "bring snacks"
    )

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.SCHEDULE
    assert event.type.payload == ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), "bring snacks",
    )
