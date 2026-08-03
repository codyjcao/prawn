#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone

from prawn.discord.DiscordEvent import ScheduleRequest
from prawn.discord.DiscordResponse import (
    DiscordResponse,
    ReminderOutput,
    RemindResponse,
    ScheduledEventOutput,
    ScheduleResponse,
)
from tests.conftest import make_discord_interaction


def make_schedule_response() -> ScheduleResponse:
    return ScheduleResponse(
        guild_id=123,
        location=ScheduleRequest.Location.OTHER("the treehouse"),
        output=ScheduledEventOutput(
            name="Movie Night",
            description="Watching movies",
            start_time=datetime(2026, 1, 2, 20, 0, tzinfo=timezone.utc),
            duration_minutes=90,
        ),
    )


def test_reply_response_content():
    interaction = make_discord_interaction()
    response = DiscordResponse(
        interaction=interaction,
        kind=DiscordResponse.Kind.REPLY("hello"),
    )
    assert response.kind.kind is DiscordResponse.Kind.REPLY
    assert response.kind.payload == "hello"
    assert response._backing_interaction is interaction


def test_scheduled_response_content():
    interaction = make_discord_interaction()
    scheduled_event = make_schedule_response()
    response = DiscordResponse(
        interaction=interaction,
        kind=DiscordResponse.Kind.SCHEDULED(scheduled_event),
    )
    assert response.kind.kind is DiscordResponse.Kind.SCHEDULED
    assert response.kind.payload is scheduled_event


def test_reminded_response_content():
    interaction = make_discord_interaction()
    remind_response = RemindResponse(
        channel_id=555,
        output=ReminderOutput(
            message="take out the trash",
            remind_at=datetime(2026, 1, 1, 0, 10, tzinfo=timezone.utc),
        ),
    )
    response = DiscordResponse(
        interaction=interaction,
        kind=DiscordResponse.Kind.REMINDED(remind_response),
    )
    assert response.kind.kind is DiscordResponse.Kind.REMINDED
    assert response.kind.payload is remind_response
