#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

import discord
from discord.ext import commands

from prawn.discord.PrawnEvent import PrawnEvent, Remind
from prawn.discord.PrawnEventSource import PrawnEventSource
from tests.conftest import make_discord_bot


def test_source_registers_supported_commands():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()

    PrawnEventSource(bot=bot, event_queue=queue)

    names = {command.name for command in bot.tree.get_commands()}
    assert names == {"ask", "remind", "schedule", "summarize"}


async def test_source_yields_queued_events():
    bot = make_discord_bot()
    queue: asyncio.Queue[PrawnEvent] = asyncio.Queue()
    source = PrawnEventSource(bot=bot, event_queue=queue)
    event = PrawnEvent.REMIND_DELIVER(
        Remind.DeliverPayload(123, 222, "hello")
    )

    await queue.put(event)

    assert await anext(aiter(source)) is event
