#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.discord.DiscordEvent import DiscordEvent, LFGRequest
from prawn.discord.commands.LFGCommandBuilder import LFGCommandBuilder, render_invite_text
from tests.conftest import make_discord_interaction, make_slash_command


def make_lfg_command(queue):
    return make_slash_command(LFGCommandBuilder, "lfg", queue)


def test_render_invite_text_includes_game_and_players():
    text = render_invite_text("Valorant", 5, None)
    assert "Valorant" in text
    assert "5" in text
    assert "👍" in text


def test_render_invite_text_includes_note_when_given():
    text = render_invite_text("Valorant", 5, "ranked only")
    assert "ranked only" in text


async def test_lfg_entry_rejects_players_less_than_one():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    lfg = make_lfg_command(queue)

    await lfg(interaction, "Valorant", 0, None, None)

    assert queue.empty()
    interaction.response.send_message.assert_awaited_once()


async def test_lfg_entry_rejects_wait_minutes_less_than_one():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    lfg = make_lfg_command(queue)

    await lfg(interaction, "Valorant", 5, None, 0)

    assert queue.empty()
    interaction.response.send_message.assert_awaited_once()


async def test_lfg_entry_enqueues_request():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    lfg = make_lfg_command(queue)

    await lfg(interaction, "Valorant", 5, "ranked only", 45)

    event = await queue.get()
    assert event.type.kind is DiscordEvent.EventType.LFG
    assert event.type.payload == LFGRequest(
        "Valorant", 5, "ranked only", 45
    )


async def test_lfg_entry_enqueues_request_with_no_wait_minutes():
    interaction = make_discord_interaction()
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    lfg = make_lfg_command(queue)

    await lfg(interaction, "Valorant", 5, "ranked only", None)

    event = await queue.get()
    assert event.type.payload == LFGRequest(
        "Valorant", 5, "ranked only", None
    )
