#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.discord.DiscordEvent import DiscordEvent, Remind
from prawn.discord.commands.RemindCommandBuilder import RemindCommandBuilder
from tests.conftest import (
    make_discord_interaction,
    make_slash_command,
)


def make_remind_command(queue):
    return make_slash_command(RemindCommandBuilder, "remind", queue.put)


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
    assert event.kind is DiscordEvent.REMIND
    assert event.payload.interaction is interaction
    assert event.payload.request == Remind.Request(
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
    assert event.kind is DiscordEvent.REMIND
    assert event.payload.interaction is interaction
    assert event.payload.request == Remind.Request(
        "take out the trash", None, "tomorrow at noon"
    )


async def test_remind_entry_enqueues_with_neither():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    remind = make_remind_command(queue)

    await remind(interaction, "take out the trash", None, None)

    event = await queue.get()
    assert event.kind is DiscordEvent.REMIND
    assert event.payload.interaction is interaction
    assert event.payload.request == Remind.Request(
        "take out the trash", None, None
    )
