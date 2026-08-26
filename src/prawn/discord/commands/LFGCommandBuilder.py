#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("LFGCommandBuilder", "render_invite_text")

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable
from prawn.discord.DiscordEvent import DiscordEvent, LFGRequest

from .AbstractCommandBuilder import AbstractCommandBuilder


class LFGCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[DiscordEvent],
    ) -> None:
        @command_tree.command(
            name="lfg", description="Look for a group to play a game"
        )
        @app_commands.describe(
            game="What game, e.g. 'Valorant'",
            players="How many people are needed (including you)",
            note="Optional extra details (optional)",
            wait_minutes=(
                "How long to wait for the party to fill, in minutes "
                "(optional, defaults to 30, capped at 90)"
            ),
        )
        async def lfg(
            interaction: discord.Interaction,
            game: str,
            players: int,
            note: str | None = None,
            wait_minutes: int | None = None,
        ) -> None:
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
            await event_queue.put(event)


def render_invite_text(game: str, players: int, note: str | None) -> str:
    text = (f"Looking for **{players}** for "
            f"**{game}** — react with 👍 to join!")
    if note is not None:
        text += f"\n{note}"
    return text
