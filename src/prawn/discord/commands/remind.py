#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime

import discord

from prawn.protocols import AsyncPuttable
from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent, RemindRequest
from prawn.discord.DiscordResponse import ReminderOutput


async def remind(
    interaction: discord.Interaction,
    message: str,
    timer: str | None,
    time: str | None,
    queue: AsyncPuttable[DiscordEvent]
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
    await queue.put(event)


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
