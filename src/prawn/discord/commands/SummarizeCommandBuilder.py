#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("SummarizeCommandBuilder",)

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable

from prawn.discord.PrawnEvent import PrawnEvent, Summarize

from .AbstractCommandBuilder import AbstractCommandBuilder


class SummarizeCommandBuilder(AbstractCommandBuilder[PrawnEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[PrawnEvent],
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
            event = PrawnEvent.SUMMARIZE(
                Summarize.Payload(interaction, timeframe)
            )
            await event_queue.put(event)
