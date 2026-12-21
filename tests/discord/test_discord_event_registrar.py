#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock

import discord
from discord.ext import commands

from prawn_discord.DiscordEventRegistrar import DiscordEventRegistrar
from prawn_discord.DiscordEvent import Ask, Author, DiscordEvent, FactCheck
from tests.conftest import make_discord_interaction, make_discord_message


def test_registrar_registers_supported_commands():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    handler = AsyncMock()

    DiscordEventRegistrar(bot=bot, handler=handler)

    names = {command.name for command in bot.tree.get_commands()}
    assert names == {
        "ask", "lfg", "remind", "schedule", "summarize", "Fact Check"
    }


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


async def test_registered_ask_requires_only_a_question():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    handler = AsyncMock()
    DiscordEventRegistrar(bot=bot, handler=handler)
    command = bot.tree.get_command("ask")
    assert command is not None
    assert [(param.name, param.required) for param in command.parameters] == [
        ("question", True)
    ]
    interaction = make_discord_interaction()

    await command.callback(interaction, "How do I play Ahri?")

    interaction.response.defer.assert_awaited_once_with()
    handler.assert_awaited_once_with(
        DiscordEvent.ASK(
            Ask.Payload(interaction, Ask.Request("How do I play Ahri?"))
        )
    )


async def test_registered_fact_check_captures_selected_message():
    bot = commands.Bot(command_prefix="", intents=discord.Intents.none())
    handler = AsyncMock()
    DiscordEventRegistrar(bot=bot, handler=handler)
    command = bot.tree.get_command(
        "Fact Check", type=discord.AppCommandType.message
    )
    assert command is not None
    interaction = make_discord_interaction()
    message = make_discord_message(
        content="The patch doubled the cooldown.",
        author_name="Alice",
        author_id=333,
    )
    message.channel.id = 555
    message.jump_url = "https://discord.com/channels/1/555/123456789"
    message.reference = None

    await command.callback(interaction, message)

    interaction.response.defer.assert_awaited_once_with()
    event = handler.await_args.args[0]
    assert event.kind is DiscordEvent.FACT_CHECK
    assert event.payload.request == FactCheck.Request(
        123456789,
        555,
        "https://discord.com/channels/1/555/123456789",
        Author(333, "Alice"),
        "The patch doubled the cooldown.",
        message.created_at,
        None,
    )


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
