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


class RemindResponse(NamedTuple):
    channel_id: int
    output: ReminderOutput


class DiscordResponse:
    """Bot-originated outbound payloads, delivered via DiscordClient.push().
    Not an Event: responses have no meaningful timestamp of their own, and
    carry their own reply-address (the interaction to deliver through)
    instead of the request/response shape being unified."""

    class Kind(TaggedEnum):
        REPLY = str
        SCHEDULED = ScheduleResponse
        REMINDED = RemindResponse

    def __init__(self, interaction: discord.Interaction, kind: Kind):
        self.__backing_interaction = interaction
        self.__kind = kind

    @property
    def _backing_interaction(self) -> discord.Interaction:
        return self.__backing_interaction

    @property
    def kind(self) -> Kind:
        return self.__kind
