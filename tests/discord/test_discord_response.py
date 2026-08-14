#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone

from prawn.discord.DiscordEvent import ScheduleRequest
from prawn.discord.DiscordResponse import (
    DiscordResponse,
    LFGInviteResponse,
    LFGReadyResponse,
    RemindAckResponse,
    RemindMessageResponse,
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
        response_type=DiscordResponse.ResponseType.REPLY("hello"),
    )
    assert response.type.kind is DiscordResponse.ResponseType.REPLY
    assert response.type.payload == "hello"
    assert response._backing_interaction is interaction


def test_scheduled_response_content():
    interaction = make_discord_interaction()
    scheduled_event = make_schedule_response()
    response = DiscordResponse(
        interaction=interaction,
        response_type=DiscordResponse.ResponseType.SCHEDULED(scheduled_event),
    )
    assert response.type.kind is DiscordResponse.ResponseType.SCHEDULED
    assert response.type.payload is scheduled_event


def test_remind_ack_response_content():
    interaction = make_discord_interaction()
    ack = RemindAckResponse(
        message="take out the trash",
        remind_at=datetime(2026, 1, 1, 0, 10, tzinfo=timezone.utc),
    )
    response = DiscordResponse(
        interaction=interaction,
        response_type=DiscordResponse.ResponseType.REMIND_ACK(ack),
    )
    assert response.type.kind is DiscordResponse.ResponseType.REMIND_ACK
    assert response.type.payload is ack
    assert response._backing_interaction is interaction


def test_remind_message_response_has_no_backing_interaction():
    message = RemindMessageResponse(
        channel_id=555, message="take out the trash"
    )
    response = DiscordResponse(
        response_type=DiscordResponse.ResponseType.REMIND_MESSAGE(message),
    )
    assert response.type.kind is DiscordResponse.ResponseType.REMIND_MESSAGE
    assert response.type.payload is message
    assert response._backing_interaction is None


def test_lfg_invite_response_content():
    interaction = make_discord_interaction()
    invite = LFGInviteResponse(
        game="Valorant", players=5, note=None, wait_minutes=None
    )
    response = DiscordResponse(
        interaction=interaction,
        response_type=DiscordResponse.ResponseType.LFG_INVITE(invite),
    )
    assert response.type.kind is DiscordResponse.ResponseType.LFG_INVITE
    assert response.type.payload is invite
    assert response._backing_interaction is interaction


def test_lfg_ready_response_has_no_backing_interaction():
    ready = LFGReadyResponse(channel_id=555, message="party's ready")
    response = DiscordResponse(
        response_type=DiscordResponse.ResponseType.LFG_READY(ready),
    )
    assert response.type.kind is DiscordResponse.ResponseType.LFG_READY
    assert response.type.payload is ready
    assert response._backing_interaction is None
