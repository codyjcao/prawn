#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import MagicMock

import discord

from prawn.discord.PrawnEvent import PrawnEvent, ScheduleEvent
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
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", None, None, None,
    )

    assert queue.empty()


async def test_schedule_entry_rejects_both_channel_and_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()
    voice_channel = MagicMock(spec=discord.VoiceChannel)
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", voice_channel,
        "the treehouse", None
    )

    assert queue.empty()


async def test_schedule_entry_enqueues_with_voice_channel():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()
    voice_channel = MagicMock(spec=discord.VoiceChannel)
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", voice_channel,
        None, None
    )

    event = await queue.get()
    assert event.kind is PrawnEvent.SCHEDULE
    assert event.payload.interaction is interaction
    location = event.payload.request.location
    assert location.kind is ScheduleEvent.Request.Location.VOICE
    assert location.payload is voice_channel


async def test_schedule_entry_enqueues_with_stage_channel():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()
    stage_channel = MagicMock(spec=discord.StageChannel)
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", stage_channel,
        None, None
    )

    event = await queue.get()
    assert event.kind is PrawnEvent.SCHEDULE
    assert event.payload.interaction is interaction
    location = event.payload.request.location
    assert location.kind is ScheduleEvent.Request.Location.STAGE
    assert location.payload is stage_channel


async def test_schedule_entry_enqueues_with_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()
    schedule = make_schedule_command(queue)

    await schedule(
        interaction, "movie night", "next friday at 8pm", None,
        "the treehouse", "bring snacks"
    )

    event = await queue.get()
    assert event.kind is PrawnEvent.SCHEDULE
    assert event.payload.interaction is interaction
    assert event.payload.request == ScheduleEvent.Request(
        "movie night", "next friday at 8pm",
        ScheduleEvent.Request.Location.OTHER("the treehouse"), "bring snacks",
    )
