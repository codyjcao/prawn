#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import discord

from prawn_discord.DiscordEvent import Author, ScheduleEvent
from prawn_discord.delegates.ConcreteScheduleEventDelegate import (
    ConcreteScheduleEventDelegate,
    ScheduledEventTiming,
)


def make_delegate(start_time: datetime, duration_minutes: int = 60):
    session = MagicMock()
    session.input = AsyncMock()
    session.output = AsyncMock(
        return_value=ScheduledEventTiming(start_time, duration_minutes)
    )
    session_factory = MagicMock(return_value=session)
    return (
        ConcreteScheduleEventDelegate(session_factory),
        session,
        session_factory,
    )


async def test_creates_scheduled_event_and_acknowledges_it():
    start_time = datetime(2026, 9, 11, 0, 0, tzinfo=timezone.utc)
    delegate, session, session_factory = make_delegate(
        start_time,
        duration_minutes=90,
    )
    creator = MagicMock()
    creator.create_scheduled_event = AsyncMock()
    reply_target = MagicMock()
    reply_target.reply = AsyncMock()
    location = ScheduleEvent.Request.Location.OTHER("the treehouse")

    await delegate.schedule_event(
        creator,
        Author(222, "Codes"),
        ScheduleEvent.Request(
            "Movie Night",
            "tomorrow at 8pm",
            location,
            "Bring snacks",
        ),
        reply_target,
    )

    prompt = session.input.await_args.args[0]
    assert "tomorrow at 8pm" in prompt
    assert prompt.startswith("[Codes (222)]")
    assert "Movie Night" not in prompt
    assert "Bring snacks" in prompt
    session.output.assert_awaited_once_with(ScheduledEventTiming)
    creator.create_scheduled_event.assert_awaited_once_with(
        "Movie Night",
        "Bring snacks",
        start_time,
        start_time + timedelta(minutes=90),
        location,
    )
    formatted_time = discord.utils.format_dt(start_time, style="f")
    reply_target.reply.assert_awaited_once_with(
        f"Scheduled **Movie Night** for {formatted_time}."
    )
    session_factory.assert_called_once_with()


async def test_defaults_duration_when_description_is_missing():
    start_time = datetime(2026, 9, 11, tzinfo=timezone.utc)
    delegate, session, _ = make_delegate(start_time)
    creator = MagicMock()
    creator.create_scheduled_event = AsyncMock()
    reply_target = MagicMock()
    reply_target.reply = AsyncMock()

    await delegate.schedule_event(
        creator,
        Author(222, "Codes"),
        ScheduleEvent.Request(
            "movie night",
            "tomorrow",
            ScheduleEvent.Request.Location.OTHER("the treehouse"),
            None,
        ),
        reply_target,
    )

    prompt = session.input.await_args.args[0]
    assert "When: tomorrow." in prompt
    assert "Description: (none provided)." in prompt
    assert "use 60 minutes" in prompt
    creator.create_scheduled_event.assert_awaited_once_with(
        "movie night",
        None,
        start_time,
        start_time + timedelta(minutes=60),
        ScheduleEvent.Request.Location.OTHER("the treehouse"),
    )


async def test_duration_can_be_in_description():
    start_time = datetime(2026, 9, 11, tzinfo=timezone.utc)
    delegate, session, _ = make_delegate(
        start_time,
        duration_minutes=120,
    )
    creator = MagicMock()
    creator.create_scheduled_event = AsyncMock()
    reply_target = MagicMock()
    reply_target.reply = AsyncMock()

    await delegate.schedule_event(
        creator,
        Author(222, "Codes"),
        ScheduleEvent.Request(
            "movie night",
            "tomorrow at 8pm",
            ScheduleEvent.Request.Location.OTHER("the treehouse"),
            "Bring snacks; lasting 2 hours",
        ),
        reply_target,
    )

    prompt = session.input.await_args.args[0]
    assert "lasting 2 hours" in prompt
    creator.create_scheduled_event.assert_awaited_once_with(
        "movie night",
        "Bring snacks; lasting 2 hours",
        start_time,
        start_time + timedelta(hours=2),
        ScheduleEvent.Request.Location.OTHER("the treehouse"),
    )
