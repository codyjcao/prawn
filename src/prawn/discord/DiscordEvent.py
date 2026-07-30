#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEvent", "ScheduleRequest")

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import NamedTuple
from tagged_enum import TaggedEnum

import discord

from prawn.primitives import Event


class ScheduleRequest(NamedTuple):
    class Location(TaggedEnum):
        VOICE = discord.VoiceChannel
        STAGE = discord.StageChannel
        OTHER = str
    what: str
    when: str
    # a voice/stage channel, or free text for "somewhere else"
    location: Location
    description: str | None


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


class DiscordEvent(Event):
    class EventType(TaggedEnum):
        # from bot
        REPLY = str
        SCHEDULED = ScheduleResponse

        # from discord member
        SUMMARIZE_TIMEFRAME = str | None # optional lookback window
        QUESTION = str
        SCHEDULE = ScheduleRequest


    def __init__(
        self,
        interaction: discord.Interaction,
        event_type: EventType,
    ):
        match event_type:
            case (self.EventType(kind=self.EventType.REPLY)
                  | self.EventType(kind=self.EventType.SCHEDULED)):
                self.__timestamp = datetime.now(timezone.utc)
            case _:
                self.__timestamp = interaction.created_at

        self.__backing_interaction = interaction
        self.__event_type = event_type

    @property
    def timestamp(self) -> datetime:
        return self.__timestamp

    @property
    def type(self) -> EventType:
        return self.__event_type

    @property
    def _backing_interaction(self) -> discord.Interaction:
        return self.__backing_interaction

    @property
    def __creator(self) -> tuple[str, int]: # name, id
        return (
            self.__backing_interaction.user.display_name,
            self.__backing_interaction.user.id
        )

    @property
    def creator(self) -> str:
        return self.__creator[0]

    @property
    def creator_id(self) -> int:
        return self.__creator[1]
    
    @property
    def channel_id(self) -> int:
        assert self._backing_interaction.channel_id is not None
        return self._backing_interaction.channel_id
