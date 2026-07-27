#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    ScheduledEventOutput,
    ScheduleRequest,
    ScheduleResponse,
)
from tests.conftest import make_discord_interaction


def test_question_event_content():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("what do you think?"),
    )
    assert event.content.kind is DiscordEvent.EventType.QUESTION
    assert event.content.item == "what do you think?"


def test_question_event_timestamp_is_interaction_created_at():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )
    assert event.timestamp == interaction.created_at


def test_summarize_timeframe_event_content():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(
            "a couple hours"
        ),
    )
    assert event.content.kind is DiscordEvent.EventType.SUMMARIZE_TIMEFRAME
    assert event.content.item == "a couple hours"


def test_summarize_timeframe_event_allows_no_timeframe():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )
    assert event.content.kind is DiscordEvent.EventType.SUMMARIZE_TIMEFRAME
    assert event.content.item is None


def test_summarize_timeframe_event_timestamp_is_interaction_created_at():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )
    assert event.timestamp == interaction.created_at


def test_reply_event_content():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.REPLY("hello"),
    )
    assert event.content.kind is DiscordEvent.EventType.REPLY
    assert event.content.item == "hello"


def test_reply_event_timestamp_is_now_not_interaction_created_at():
    interaction = make_discord_interaction()

    before = datetime.now(timezone.utc)
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.REPLY("hello"),
    )
    after = datetime.now(timezone.utc)

    assert before <= event.timestamp <= after
    assert event.timestamp != interaction.created_at


def test_schedule_event_content():
    interaction = make_discord_interaction()
    request = ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), None,
    )
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULE(request),
    )
    assert event.content.kind is DiscordEvent.EventType.SCHEDULE
    assert event.content.item == request


def test_schedule_event_timestamp_is_interaction_created_at():
    interaction = make_discord_interaction()
    request = ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), None,
    )
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULE(request),
    )
    assert event.timestamp == interaction.created_at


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


def test_scheduled_event_content():
    interaction = make_discord_interaction()
    scheduled_event = make_schedule_response()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULED(scheduled_event),
    )
    assert event.content.kind is DiscordEvent.EventType.SCHEDULED
    assert event.content.item is scheduled_event


def test_scheduled_event_timestamp_is_now_not_interaction_created_at():
    interaction = make_discord_interaction()
    scheduled_event = make_schedule_response()

    before = datetime.now(timezone.utc)
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULED(scheduled_event),
    )
    after = datetime.now(timezone.utc)

    assert before <= event.timestamp <= after
    assert event.timestamp != interaction.created_at


def test_creator_reads_interaction_user_display_name():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )
    assert event.creator == "Codes"


def test_creator_id_reads_interaction_user_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )
    assert event.creator_id == 222
