#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("RemindCommandBuilder",)

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable
from prawn.discord.DiscordEvent import DiscordEvent, RemindRequest

from .AbstractCommandBuilder import AbstractCommandBuilder


class RemindCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[DiscordEvent],
    ) -> None:
        @command_tree.command(
            name="remind", description="Set a reminder"
        )
        @app_commands.describe(
            message="What to be reminded about",
            timer=(
                "How long from now, e.g. 'in 10 minutes' (omit if using "
                "`time`; defaults to 10 minutes if both are omitted)"
            ),
            time=(
                "When it should happen, e.g. 'tomorrow at noon' (omit if "
                "using `timer`)"
            ),
        )
        async def remind(
            interaction: discord.Interaction,
            message: str,
            timer: str | None = None,
            time: str | None = None,
        ) -> None:
            if timer is not None and time is not None:
                await interaction.response.send_message(
                    "Specify at most one of `timer` or `time`.",
                    ephemeral=True,
                )
                return

            await interaction.response.defer()
            event = DiscordEvent(
                interaction=interaction,
                event_type=DiscordEvent.EventType.REMIND(
                    RemindRequest(message, timer, time)
                )
            )
            await event_queue.put(event)
