#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime

import discord

from prawn.protocols import AsyncPuttable
from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest
from prawn.discord.DiscordResponse import ScheduledEventOutput


async def schedule(
    interaction: discord.Interaction,
    what: str,
    when: str,
    channel: discord.VoiceChannel | discord.StageChannel | None,
    location: str | None,
    description: str | None,
    queue: AsyncPuttable[DiscordEvent]
) -> None:
    # Discord bot handler registration function
    resolved_location: ScheduleRequest.Location
    if channel is not None and location is None:
        if isinstance(channel, discord.VoiceChannel):
            resolved_location = ScheduleRequest.Location.VOICE(channel)
        elif isinstance(channel, discord.StageChannel):
            resolved_location = ScheduleRequest.Location.STAGE(channel)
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
            ScheduleRequest(what, when, resolved_location, description)
        )
    )
    await queue.put(event)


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