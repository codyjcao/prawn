#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.discord.DiscordEvent import Ask, DiscordEvent
from prawn.discord.commands.AskCommandBuilder import AskCommandBuilder
from tests.conftest import make_discord_interaction, make_slash_command


async def test_ask_entry_enqueues_mode_and_question():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    ask = make_slash_command(AskCommandBuilder, "ask", queue.put)

    await ask(
        interaction,
        "best agent comp for Bind?",
        Ask.Request.Mode.VALORANT,
    )

    interaction.response.defer.assert_awaited_once()
    event = await queue.get()
    assert event.kind is DiscordEvent.ASK
    assert event.payload.interaction is interaction
    assert event.payload.request == Ask.Request(
        "best agent comp for Bind?", Ask.Request.Mode.VALORANT
    )
