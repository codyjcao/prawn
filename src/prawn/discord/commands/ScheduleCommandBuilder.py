#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduleCommandBuilder", "respond_to_schedule_command")

from datetime import datetime

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable
from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest
from prawn.discord.DiscordResponse import ScheduledEventOutput

from .AbstractCommandBuilder import AbstractCommandBuilder


class ScheduleCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[DiscordEvent],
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
            description="Optional extra details for the event (optional)",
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
            resolved_location: ScheduleRequest.Location
            if channel is not None and location is None:
                if isinstance(channel, discord.VoiceChannel):
                    resolved_location = ScheduleRequest.Location.VOICE(
                        channel
                    )
                elif isinstance(channel, discord.StageChannel):
                    resolved_location = ScheduleRequest.Location.STAGE(
                        channel
                    )
            elif location is not None and channel is None:
                resolved_location = ScheduleRequest.Location.OTHER(location)
            else:
                await interaction.response.send_message(
                    "Specify exactly one of `channel` or `location`.",
                    ephemeral=True,
                )
                return

            await interaction.response.defer()
            event = DiscordEvent(
                interaction=interaction,
                event_type=DiscordEvent.EventType.SCHEDULE(
                    ScheduleRequest(
                        what, when, resolved_location, description
                    )
                )
            )
            await event_queue.put(event)


async def respond_to_schedule_command(
    request: ScheduleRequest,
    author: str,
    created_at: datetime,
    session: LanguageModelSession,
) -> ScheduledEventOutput:
    await session.input(
        f"[{author}] Translate this into a scheduled event. The current "
        f"time is {created_at.isoformat()}. "
        f"What: {request.what}. When: {request.when}. "
        f"Description: {request.description or '(none given)'}. "
        "Resolve `when` (which may be relative, e.g. 'next friday at 8pm' "
        "or 'in 2 hours') into an absolute start_time using the current "
        "time above as the reference point. Estimate a reasonable "
        "duration_minutes if none is implied or given (default to 60)."
    )
    return await session.output(ScheduledEventOutput)
