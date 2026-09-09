#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduleCommandBuilder",)

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable
from prawn.discord.PrawnEvent import PrawnEvent, ScheduleEvent

from .AbstractCommandBuilder import AbstractCommandBuilder


class ScheduleCommandBuilder(AbstractCommandBuilder[PrawnEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[PrawnEvent],
    ) -> None:
        @command_tree.command(
            name="schedule", description="Schedule an event"
        )
        @app_commands.describe(
            what="What the event is, e.g. 'movie night'",
            when=(
                "When it should happen, e.g. 'next friday at 8pm' or "
                "'in 2 hours'"
            ),
            channel=(
                "Which voice/stage channel to host it in (omit if using "
                "`location`)"
            ),
            location=(
                "Somewhere else it's happening, e.g. 'Alice's place' "
                "(omit if using `channel`)"
            ),
            description=(
                "Optional details, including duration if relevant, e.g. "
                "'lasting 2 hours'"
            ),
        )
        async def schedule(
            interaction: discord.Interaction,
            what: str,
            when: str,
            channel: (
                discord.VoiceChannel | discord.StageChannel | None
            ) = None,
            location: str | None = None,
            description: str | None = None,
        ) -> None:
            resolved_location: ScheduleEvent.Request.Location
            if channel is not None and location is None:
                if isinstance(channel, discord.VoiceChannel):
                    resolved_location = ScheduleEvent.Request.Location.VOICE(
                        channel
                    )
                elif isinstance(channel, discord.StageChannel):
                    resolved_location = ScheduleEvent.Request.Location.STAGE(
                        channel
                    )
            elif location is not None and channel is None:
                resolved_location = ScheduleEvent.Request.Location.OTHER(
                    location
                )
            else:
                await interaction.response.send_message(
                    "Specify exactly one of `channel` or `location`.",
                    ephemeral=True,
                )
                return

            await interaction.response.defer()
            event = PrawnEvent.SCHEDULE(
                ScheduleEvent.Payload(
                    interaction,
                    ScheduleEvent.Request(
                        what, when, resolved_location, description,
                    ),
                )
            )
            await event_queue.put(event)
