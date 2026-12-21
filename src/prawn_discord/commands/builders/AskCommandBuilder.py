#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AskCommandBuilder",)

from collections.abc import Awaitable, Callable

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn_discord.DiscordEvent import Ask, DiscordEvent

from .AbstractCommandBuilder import AbstractCommandBuilder


class AskCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        handler: Callable[[DiscordEvent], Awaitable[None]],
    ) -> None:
        @command_tree.command(
            name="ask", description="Ask the bot something"
        )
        @app_commands.describe(question="What to ask")
        async def ask(
            interaction: discord.Interaction,
            question: str,
        ) -> None:
            await interaction.response.defer()
            event = DiscordEvent.ASK(
                Ask.Payload(interaction, Ask.Request(question))
            )
            await handler(event)
