#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone

from prawn.discord.DiscordEvent import (
    AskMode, AskRequest, DiscordEvent, LFGTimeoutPayload, ScheduleRequest,
)
from tests.conftest import make_discord_interaction


def test_ask_event_content():
    interaction = make_discord_interaction()
    request = AskRequest("what do you think?", AskMode.GENERAL)
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(request),
    )
    assert event.type.kind is DiscordEvent.EventType.ASK
    assert event.type.payload == request


def test_ask_event_timestamp_is_interaction_created_at():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hi", AskMode.GENERAL)
        ),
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
    assert event.type.kind is DiscordEvent.EventType.SUMMARIZE_TIMEFRAME
    assert event.type.payload == "a couple hours"


def test_summarize_timeframe_event_allows_no_timeframe():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )
    assert event.type.kind is DiscordEvent.EventType.SUMMARIZE_TIMEFRAME
    assert event.type.payload is None


def test_summarize_timeframe_event_timestamp_is_interaction_created_at():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )
    assert event.timestamp == interaction.created_at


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
    assert event.type.kind is DiscordEvent.EventType.SCHEDULE
    assert event.type.payload == request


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


def test_creator_reads_interaction_user_display_name():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hi", AskMode.GENERAL)
        ),
    )
    assert event.creator == "Codes"


def test_creator_id_reads_interaction_user_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hi", AskMode.GENERAL)
        ),
    )
    assert event.creator_id == 222


def test_interaction_less_event_requires_explicit_channel_id():
    event = DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_TIMEOUT(
            LFGTimeoutPayload(999)
        ),
    )
    assert event.channel_id == 555
    assert event._backing_interaction is None


def test_interaction_less_event_defaults_timestamp_to_now():
    before = datetime.now(timezone.utc)
    event = DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_TIMEOUT(
            LFGTimeoutPayload(999)
        ),
    )
    after = datetime.now(timezone.utc)
    assert before <= event.timestamp <= after


def test_explicit_channel_id_overrides_interaction_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        channel_id=777,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hi", AskMode.GENERAL)
        ),
    )
    assert event.channel_id == 777
