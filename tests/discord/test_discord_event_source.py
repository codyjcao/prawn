#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import MagicMock

import discord
from discord.ext import commands

from prawn.discord.DiscordEvent import AskMode, AskRequest, DiscordEvent
from prawn.discord.DiscordEventSource import DiscordEventSource
from tests.conftest import make_discord_bot, make_discord_interaction


async def test_aiter_yields_events_put_on_the_queue():
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    source = DiscordEventSource(bot=make_discord_bot(), event_queue=queue)

    event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hi", AskMode.GENERAL)
        ),
    )
    await queue.put(event)

    received = await anext(aiter(source))
    assert received is event


def test_registers_all_command_builders_and_ask_mode_choices():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    DiscordEventSource(bot=bot, event_queue=asyncio.Queue())

    command_names = {command.name for command in bot.tree.get_commands()}
    assert command_names == {
        "ask", "lfg", "remind", "schedule", "summarize"
    }
    assert "lol" not in command_names
    assert "valorant" not in command_names

    ask_command = bot.tree.get_command("ask")
    assert ask_command is not None
    parameters = {parameter.name: parameter for parameter in ask_command.parameters}
    mode = parameters["mode"]

    assert mode.required is False
    assert mode.default is AskMode.GENERAL
    assert [(choice.name, choice.value) for choice in mode.choices] == [
        ("General", "General"),
        ("League of Legends", "League of Legends"),
        ("Valorant", "Valorant"),
    ]


async def test_thumb_reaction_enqueues_lfg_reaction_event():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    DiscordEventSource(bot=bot, event_queue=queue)

    payload = MagicMock(spec=discord.RawReactionActionEvent)
    payload.emoji.name = "👍"
    payload.member.bot = False
    payload.channel_id = 111
    payload.message_id = 222
    payload.user_id = 333

    await bot.on_raw_reaction_add(payload)

    event = queue.get_nowait()
    assert event.channel_id == 111
    assert event.type.kind is DiscordEvent.EventType.LFG_REACTION
    assert event.type.payload.message_id == 222
    assert event.type.payload.user_id == 333
