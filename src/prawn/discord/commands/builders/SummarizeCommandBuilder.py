#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("SummarizeCommandBuilder",)

from collections.abc import Awaitable, Callable

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.discord.DiscordEvent import DiscordEvent, Summarize

from .AbstractCommandBuilder import AbstractCommandBuilder


class SummarizeCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        handler: Callable[[DiscordEvent], Awaitable[None]],
    ) -> None:
        @command_tree.command(
            name="summarize",
            description="Summarize recent channel activity",
        )
        @app_commands.describe(
            timeframe=(
                "How far back to look, e.g. '2 hours' or '10m' (optional)"
            )
        )
        async def summarize(
            interaction: discord.Interaction,
            timeframe: str | None = None,
        ) -> None:
            await interaction.response.defer()
            event = DiscordEvent.SUMMARIZE(
                Summarize.Payload(interaction, timeframe)
            )
            await handler(event)
