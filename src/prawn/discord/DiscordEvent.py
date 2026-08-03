#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEvent", "ScheduleRequest")

from datetime import datetime
from typing import NamedTuple
from tagged_enum import TaggedEnum

import discord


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


class RemindRequest(NamedTuple):
    message: str
    # relative delay, e.g. "in 10 minutes" (mutually exclusive with `time`)
    timer: str | None
    # absolute time, e.g. "tomorrow at noon" (mutually exclusive with `timer`)
    time: str | None


class DiscordEvent:
    """Inbound events, raised by a discord member's interaction with the
    bot (e.g. a slash command)."""

    class EventType(TaggedEnum):
        SUMMARIZE_TIMEFRAME = str | None # optional lookback window
        QUESTION = str
        SCHEDULE = ScheduleRequest
        REMIND = RemindRequest

    def __init__(
        self,
        interaction: discord.Interaction,
        event_type: EventType,
    ):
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
