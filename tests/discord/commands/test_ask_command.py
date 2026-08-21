#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.discord.DiscordEvent import (
    AskMode, AskRequest, DiscordEvent,
)
from prawn.discord.commands.AskCommandBuilder import AskCommandBuilder
from tests.conftest import make_discord_interaction, make_slash_command


async def test_ask_entry_enqueues_mode_and_question():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    ask = make_slash_command(AskCommandBuilder, "ask", queue)

    await ask(
        interaction,
        "best agent comp for Bind?",
        AskMode.VALORANT,
    )

    interaction.response.defer.assert_awaited_once()
    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.ASK
    assert event.type.payload == AskRequest(
        "best agent comp for Bind?", AskMode.VALORANT
    )
