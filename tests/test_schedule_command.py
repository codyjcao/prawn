#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import discord

from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest
from prawn.discord.commands.schedule import (
    handle_schedule_command,
    schedule,
)
from prawn.sessions import LanguageModelSession
from tests.conftest import (
    StructuredStubLanguageModel,
    make_discord_interaction,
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


async def test_handle_schedule_command_resolves_output():
    request = ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), None,
    )

    output = await handle_schedule_command(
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

    await schedule(
        interaction, "movie night", "next friday at 8pm", None, None, None,
        queue
    )

    interaction.response.send_message.assert_awaited_once()
    interaction.response.defer.assert_not_called()
    assert queue.empty()


async def test_schedule_entry_rejects_both_channel_and_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    voice_channel = MagicMock(spec=discord.VoiceChannel)

    await schedule(
        interaction, "movie night", "next friday at 8pm", voice_channel,
        "the treehouse", None, queue
    )

    interaction.response.send_message.assert_awaited_once()
    interaction.response.defer.assert_not_called()
    assert queue.empty()


async def test_schedule_entry_enqueues_with_voice_channel():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    voice_channel = MagicMock(spec=discord.VoiceChannel)

    await schedule(
        interaction, "movie night", "next friday at 8pm", voice_channel,
        None, None, queue
    )

    interaction.response.defer.assert_awaited_once()
    event = await queue.get()
    assert event.content.kind is DiscordEvent.EventType.SCHEDULE
    location = event.content.item.location
    assert location.kind is ScheduleRequest.Location.VOICE
    assert location.item is voice_channel


async def test_schedule_entry_enqueues_with_stage_channel():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    stage_channel = MagicMock(spec=discord.StageChannel)

    await schedule(
        interaction, "movie night", "next friday at 8pm", stage_channel,
        None, None, queue
    )

    interaction.response.defer.assert_awaited_once()
    event = await queue.get()
    assert event.content.kind is DiscordEvent.EventType.SCHEDULE
    location = event.content.item.location
    assert location.kind is ScheduleRequest.Location.STAGE
    assert location.item is stage_channel


async def test_schedule_entry_enqueues_with_location():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()

    await schedule(
        interaction, "movie night", "next friday at 8pm", None,
        "the treehouse", "bring snacks", queue
    )

    interaction.response.defer.assert_awaited_once()
    event = await queue.get()
    assert event.content.kind is DiscordEvent.EventType.SCHEDULE
    assert event.content.item == ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), "bring snacks",
    )
