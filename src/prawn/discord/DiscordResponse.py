#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordResponse",)

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import NamedTuple
from tagged_enum import TaggedEnum

import discord

from .DiscordEvent import ScheduleRequest


@dataclass(frozen=True)
class ScheduledEventOutput:
    name: str
    description: str | None
    start_time: datetime
    duration_minutes: int

    @property
    def end_time(self) -> datetime:
        return self.start_time + timedelta(minutes=self.duration_minutes)


class ScheduleResponse(NamedTuple):
    guild_id: int
    # a voice/stage channel, or free text for "somewhere else"
    location: ScheduleRequest.Location
    output: ScheduledEventOutput


@dataclass(frozen=True)
class ReminderOutput:
    message: str
    remind_at: datetime


class RemindAckResponse(NamedTuple):
    message: str
    remind_at: datetime


class RemindMessageResponse(NamedTuple):
    channel_id: int
    message: str


class LFGInviteResponse(NamedTuple):
    game: str
    players: int
    note: str | None
    wait_minutes: int | None


class LFGReadyResponse(NamedTuple):
    channel_id: int
    message: str


class LFGTimeoutResponse(NamedTuple):
    channel_id: int
    message: str


class DiscordResponse:
    """Bot-originated outbound payloads, delivered via
    DiscordResponseSink.push().
    Not an Event: responses have no meaningful timestamp of their own, and
    carry their own reply-address (the interaction to deliver through, or
    None for channel-targeted responses with no backing interaction)
    instead of the request/response shape being unified."""

    class ResponseType(TaggedEnum):
        REPLY = str
        SCHEDULED = ScheduleResponse
        REMIND_ACK = RemindAckResponse
        REMIND_MESSAGE = RemindMessageResponse
        LFG_INVITE = LFGInviteResponse
        LFG_READY = LFGReadyResponse
        LFG_TIMEOUT = LFGTimeoutResponse

    def __init__(
        self,
        response_type: ResponseType,
        interaction: discord.Interaction | None = None,
    ):
        self.__backing_interaction = interaction
        self.__type = response_type

    @property
    def _backing_interaction(self) -> discord.Interaction | None:
        return self.__backing_interaction

    @property
    def type(self) -> ResponseType:
        return self.__type
