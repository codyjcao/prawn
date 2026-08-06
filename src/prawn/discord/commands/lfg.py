#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("lfg", "render_invite_text")

import discord

from prawn.protocols import AsyncPuttable
from prawn.discord.DiscordEvent import DiscordEvent, LFGRequest


async def lfg(
    interaction: discord.Interaction,
    game: str,
    players: int,
    note: str | None,
    wait_minutes: int | None,
    queue: AsyncPuttable[DiscordEvent]
) -> None:
    # Discord bot handler registration function
    if players < 1:
        await interaction.response.send_message(
            "`players` must be at least 1.",
            ephemeral=True,
        )
        return

    if wait_minutes is not None and wait_minutes < 1:
        await interaction.response.send_message(
            "`wait_minutes` must be at least 1.",
            ephemeral=True,
        )
        return

    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.LFG(
            LFGRequest(game, players, note, wait_minutes)
        )
    )
    await queue.put(event)


def render_invite_text(game: str, players: int, note: str | None) -> str:
    text = (f"Looking for **{players}** for "
            f"**{game}** — react with 👍 to join!")
    if note is not None:
        text += f"\n{note}"
    return text
