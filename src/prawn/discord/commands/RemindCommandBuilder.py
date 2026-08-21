#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("RemindCommandBuilder", "respond_to_remind_command")

from datetime import datetime

import discord
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable
from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent, RemindRequest
from prawn.discord.DiscordResponse import ReminderOutput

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


async def respond_to_remind_command(
    request: RemindRequest,
    author: str,
    created_at: datetime,
    session: LanguageModelSession,
) -> ReminderOutput:
    await session.input(
        f"[{author}] Resolve this into a reminder. The current time is "
        f"{created_at.isoformat()}. "
        f"Message: {request.message}. "
        f"Timer: {request.timer or '(none given)'}. "
        f"Time: {request.time or '(none given)'}. "
        "Resolve `timer` (a relative delay, e.g. 'in 10 minutes' or "
        "'in 2 hours') or `time` (an absolute or relative point in time, "
        "e.g. 'tomorrow at noon' or 'next friday at 8pm') into an "
        "absolute remind_at using the current time above as the "
        "reference point. If neither is given, default remind_at to 10 "
        "minutes from the current time. Keep the message text as-is."
    )
    return await session.output(ReminderOutput)
