#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from datetime import datetime, timezone

from prawn.discord.DiscordEvent import DiscordEvent, RemindRequest
from prawn.discord.commands.RemindCommandBuilder import (
    RemindCommandBuilder,
    respond_to_remind_command,
)
from prawn.sessions import LanguageModelSession
from tests.conftest import (
    StructuredStubLanguageModel,
    make_discord_interaction,
    make_slash_command,
)

DRAFT = {
    "message": "take out the trash",
    "remind_at": "2026-01-01T00:10:00+00:00",
}
CREATED_AT = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _session() -> LanguageModelSession:
    return LanguageModelSession(StructuredStubLanguageModel(DRAFT))


def make_remind_command(queue):
    return make_slash_command(RemindCommandBuilder, "remind", queue)


async def test_respond_to_remind_command_resolves_output():
    request = RemindRequest("take out the trash", "in 10 minutes", None)

    output = await respond_to_remind_command(
        request=request,
        author="Codes",
        created_at=CREATED_AT,
        session=_session(),
    )

    assert output.message == "take out the trash"
    assert output.remind_at == datetime(
        2026, 1, 1, 0, 10, 0, tzinfo=timezone.utc
    )


async def test_remind_entry_rejects_both_timer_and_time():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    remind = make_remind_command(queue)

    await remind(
        interaction, "take out the trash", "in 10 minutes",
        "tomorrow at noon"
    )

    assert queue.empty()
    interaction.response.send_message.assert_awaited_once()


async def test_remind_entry_enqueues_with_timer():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    remind = make_remind_command(queue)

    await remind(
        interaction, "take out the trash", "in 10 minutes", None
    )

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.REMIND
    assert event.type.payload == RemindRequest(
        "take out the trash", "in 10 minutes", None
    )


async def test_remind_entry_enqueues_with_time():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    remind = make_remind_command(queue)

    await remind(
        interaction, "take out the trash", None, "tomorrow at noon"
    )

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.REMIND
    assert event.type.payload == RemindRequest(
        "take out the trash", None, "tomorrow at noon"
    )


async def test_remind_entry_enqueues_with_neither():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    remind = make_remind_command(queue)

    await remind(interaction, "take out the trash", None, None)

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.REMIND
    assert event.type.payload == RemindRequest(
        "take out the trash", None, None
    )
