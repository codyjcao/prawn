#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AskCommandBuilder",)

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable

from prawn.discord.DiscordEvent import AskMode, AskRequest, DiscordEvent

from .AbstractCommandBuilder import AbstractCommandBuilder


class AskCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[DiscordEvent]
    ) -> None:
        @command_tree.command(
            name="ask", description="Ask the bot something"
        )
        @app_commands.describe(
            question="What to ask",
            mode="Select a topic to enable its specialized tool",
        )
        @app_commands.choices(mode=[
            app_commands.Choice(name=mode.value, value=mode.value)
            for mode in AskMode
        ])
        async def ask(
            interaction: discord.Interaction,
            question: str,
            mode: AskMode = AskMode.GENERAL,
        ) -> None:
            await interaction.response.defer()
            event = DiscordEvent(
                interaction=interaction,
                event_type=DiscordEvent.EventType.ASK(
                    AskRequest(question, mode)
                )
            )
            await event_queue.put(event)
