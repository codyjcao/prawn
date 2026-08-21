#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import discord

from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest
from prawn.discord.commands.ScheduleCommandBuilder import (
    ScheduleCommandBuilder,
    respond_to_schedule_command,
)
from prawn.sessions import LanguageModelSession
from tests.conftest import (
    StructuredStubLanguageModel,
    make_discord_interaction,
    make_slash_command,
)

DRAFT = {
    "name": "Movie Night",
    "description": "Watching movies",
    "start_time": "2026-01-02T20:00:00+00:00",
    "duration_minutes": 90,
}
CREATED_AT = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _session() -> LanguageModelSession:
    return LanguageModelSession(StructuredStubLanguageModel(DRAFT))


def make_schedule_command(queue):
    return make_slash_command(ScheduleCommandBuilder, "schedule", queue)


async def test_respond_to_schedule_command_resolves_output():
    request = ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), None,
    )

    output = await respond_to_schedule_command(
        request=request,
        author="Codes",
        created_at=CREATED_AT,
        session=_session(),
    )

    assert output.name == "Movie Night"
    assert output.description == "Watching movies"
    assert output.start_time == datetime(
        2026, 1, 2, 20, 0, 0, tzinfo=timezone.utc
    )
    assert output.end_time == output.start_time + timedelta(minutes=90)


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
