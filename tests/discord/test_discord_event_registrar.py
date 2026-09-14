#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock

import discord
from discord.ext import commands

from prawn.discord.DiscordEventRegistrar import DiscordEventRegistrar
from prawn.discord.DiscordEvent import DiscordEvent
from tests.conftest import make_discord_interaction


def test_registrar_registers_supported_commands():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    handler = AsyncMock()

    DiscordEventRegistrar(bot=bot, handler=handler)

    names = {command.name for command in bot.tree.get_commands()}
    assert names == {"ask", "lfg", "remind", "schedule", "summarize"}


async def test_registered_command_invokes_handler():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    handler = AsyncMock()
    DiscordEventRegistrar(bot=bot, handler=handler)
    command = bot.tree.get_command("summarize")
    assert command is not None
    interaction = make_discord_interaction()

    await command.callback(interaction, "2 hours")

    event = handler.await_args.args[0]
    assert event.kind is DiscordEvent.SUMMARIZE


async def test_registered_lfg_command_invokes_shared_handler():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    handler = AsyncMock()
    DiscordEventRegistrar(bot=bot, handler=handler)
    command = bot.tree.get_command("lfg")
    assert command is not None
    interaction = make_discord_interaction()

    await command.callback(interaction, "Valorant", 5, None, None)

    event = handler.await_args.args[0]
    assert event.kind is DiscordEvent.LFG
