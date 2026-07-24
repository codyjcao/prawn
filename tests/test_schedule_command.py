#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from datetime import datetime, timezone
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
    make_discord_guild,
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


async def test_handle_schedule_command_voice_channel():
    voice_channel = MagicMock(spec=discord.VoiceChannel)
    guild = make_discord_guild()
    request = ScheduleRequest(
        "movie night", "next friday at 8pm", voice_channel, None
    )

    await handle_schedule_command(
        request=request,
        author="Codes",
        created_at=CREATED_AT,
        guild=guild,
        session=_session(),
    )

    guild.create_scheduled_event.assert_awaited_once()
    _, kwargs = guild.create_scheduled_event.call_args
    assert kwargs["entity_type"] == discord.EntityType.voice
    assert kwargs["channel"] is voice_channel
    assert "location" not in kwargs


async def test_handle_schedule_command_stage_channel():
    stage_channel = MagicMock(spec=discord.StageChannel)
    guild = make_discord_guild()
    request = ScheduleRequest(
        "movie night", "next friday at 8pm", stage_channel, None
    )

    await handle_schedule_command(
        request=request,
        author="Codes",
        created_at=CREATED_AT,
        guild=guild,
        session=_session(),
    )

    guild.create_scheduled_event.assert_awaited_once()
    _, kwargs = guild.create_scheduled_event.call_args
    assert kwargs["entity_type"] == discord.EntityType.stage_instance
    assert kwargs["channel"] is stage_channel
    assert "location" not in kwargs


async def test_handle_schedule_command_external_location():
    guild = make_discord_guild()
    request = ScheduleRequest(
        "movie night", "next friday at 8pm", "the treehouse", None
    )

    await handle_schedule_command(
        request=request,
        author="Codes",
        created_at=CREATED_AT,
        guild=guild,
        session=_session(),
    )

    guild.create_scheduled_event.assert_awaited_once()
    _, kwargs = guild.create_scheduled_event.call_args
    assert kwargs["entity_type"] == discord.EntityType.external
    assert kwargs["location"] == "the treehouse"
    assert "channel" not in kwargs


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


async def test_schedule_entry_enqueues_with_channel():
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
    assert event.content.item.location is voice_channel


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
        "movie night", "next friday at 8pm", "the treehouse", "bring snacks"
    )
