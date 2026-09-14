#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteScheduleEventDelegate",)

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import discord

from prawn.discord.DiscordEvent import ScheduleEvent
from prawn.discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler
from prawn.protocols import Replyable, ScheduledEventCreator
from prawn.sessions import LanguageModelSession


@dataclass(frozen=True)
class ScheduledEventTiming:
    start_time: datetime
    duration_minutes: int


class ConcreteScheduleEventDelegate(
    DiscordQueuedEventHandler.ScheduleEventDelegate
):
    PROMPT = (
        "Resolve the following natural-language `when` value into an "
        "absolute, timezone-aware date and time, and determine the event's "
        "duration from the `when` and `description` values. "
        "The current time is {current_time}. "
        "When: {when}. "
        "Description: {description}. "
        "Duration information may appear in either value. If neither value "
        "specifies a duration, use 60 minutes."
    )

    def __init__(self, session: LanguageModelSession):
        self.__session = session

    async def schedule_event(
        self,
        scheduled_event_creator: ScheduledEventCreator[
            ScheduleEvent.Request.Location
        ],
        request: ScheduleEvent.Request,
        reply_target: Replyable,
    ) -> None:
        current_time = datetime.now(timezone.utc)
        await self.__session.input(
            self.PROMPT.format(
                current_time=current_time.isoformat(),
                when=request.when,
                description=request.description or "(none provided)",
            )
        )
        output = await self.__session.output(ScheduledEventTiming)
        start_time = output.start_time
        duration = timedelta(minutes=output.duration_minutes)

        await scheduled_event_creator.create_scheduled_event(
            request.what,
            request.description,
            start_time,
            start_time + duration,
            request.location,
        )

        formatted_start_time = discord.utils.format_dt(start_time, style="f")
        await reply_target.reply(
            f"Scheduled **{request.what}** for {formatted_start_time}."
        )
