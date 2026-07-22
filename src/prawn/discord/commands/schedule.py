#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from datetime import datetime, timedelta

import discord
from pydantic import BaseModel

from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest


class ScheduledEventDraft(BaseModel):
    name: str
    description: str | None
    start_time: datetime
    duration_minutes: int


async def schedule(
    interaction: discord.Interaction,
    what: str,
    when: str,
    channel: discord.VoiceChannel | discord.StageChannel | None,
    location: str | None,
    description: str | None,
    queue: asyncio.Queue[DiscordEvent]
) -> None:
    # Discord bot handler registration function
    resolved_location: discord.VoiceChannel | discord.StageChannel | str
    if channel is not None and location is None:
        resolved_location = channel
    elif location is not None and channel is None:
        resolved_location = location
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


async def handle_schedule_command(
    request: ScheduleRequest,
    author: str,
    created_at: datetime,
    guild: discord.Guild,
    session: LanguageModelSession,
) -> discord.ScheduledEvent:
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
    draft = await session.output(ScheduledEventDraft)
    end_time = draft.start_time + timedelta(minutes=draft.duration_minutes)

    match request.location:
        case discord.StageChannel() as channel:
            return await guild.create_scheduled_event(
                name=draft.name,
                description=draft.description or "",
                start_time=draft.start_time,
                end_time=end_time,
                entity_type=discord.EntityType.stage_instance,
                channel=channel,
                privacy_level=discord.PrivacyLevel.guild_only,
            )
        case discord.VoiceChannel() as channel:
            return await guild.create_scheduled_event(
                name=draft.name,
                description=draft.description or "",
                start_time=draft.start_time,
                end_time=end_time,
                entity_type=discord.EntityType.voice,
                channel=channel,
                privacy_level=discord.PrivacyLevel.guild_only,
            )
        case location:
            return await guild.create_scheduled_event(
                name=draft.name,
                description=draft.description or "",
                start_time=draft.start_time,
                end_time=end_time,
                entity_type=discord.EntityType.external,
                location=location,
                privacy_level=discord.PrivacyLevel.guild_only,
            )
