#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = (
    "Ask",
    "DiscordEvent",
    "LFG",
    "Remind",
    "ScheduleEvent",
    "Summarize",
)

from enum import Enum
from typing import NamedTuple

import discord
from tagged_enum import TaggedEnum


def _interaction_channel_id(interaction: discord.Interaction) -> int:
    channel_id = interaction.channel_id
    if channel_id is None:
        raise ValueError("Discord interaction has no channel id")
    return channel_id


class Ask:
    class Request(NamedTuple):
        class Mode(str, Enum):
            GENERAL = "General"
            LOL = "League of Legends"
            VALORANT = "Valorant"

        question: str
        mode: Ask.Request.Mode

    class Payload(NamedTuple):
        interaction: discord.Interaction
        request: Ask.Request

        @property
        def channel_id(self) -> int:
            return _interaction_channel_id(self.interaction)

        @property
        def creator_id(self) -> int:
            return self.interaction.user.id


class Summarize:
    class Payload(NamedTuple):
        interaction: discord.Interaction
        timeframe: str | None

        @property
        def channel_id(self) -> int:
            return _interaction_channel_id(self.interaction)

        @property
        def creator_id(self) -> int:
            return self.interaction.user.id


class ScheduleEvent:
    class Request(NamedTuple):
        class Location(TaggedEnum):
            VOICE = discord.VoiceChannel
            STAGE = discord.StageChannel
            OTHER = str

        what: str
        when: str
        location: ScheduleEvent.Request.Location
        description: str | None

    class Payload(NamedTuple):
        interaction: discord.Interaction
        request: ScheduleEvent.Request

        @property
        def channel_id(self) -> int:
            return _interaction_channel_id(self.interaction)

        @property
        def creator_id(self) -> int:
            return self.interaction.user.id


class Remind:
    class Request(NamedTuple):
        message: str
        timer: str | None
        time: str | None

    class Payload(NamedTuple):
        interaction: discord.Interaction
        request: Remind.Request

        @property
        def channel_id(self) -> int:
            return _interaction_channel_id(self.interaction)

        @property
        def creator_id(self) -> int:
            return self.interaction.user.id

    class DeliverPayload(NamedTuple):
        channel_id: int
        creator_id: int
        message: str


class LFG:
    """ 
    Not included in the DiscordEvent union as it will be serviced directly 
    """
    class Request(NamedTuple):
        game: str
        players: int
        note: str | None
        wait_minutes: int | None

    class Payload(NamedTuple):
        interaction: discord.Interaction
        request: LFG.Request

        @property
        def channel_id(self) -> int:
            return _interaction_channel_id(self.interaction)

        @property
        def creator_id(self) -> int:
            return self.interaction.user.id


class DiscordEvent(TaggedEnum):
    """An inbound Discord event whose tag determines its complete shape."""

    SUMMARIZE = Summarize.Payload
    ASK = Ask.Payload
    SCHEDULE = ScheduleEvent.Payload
    REMIND = Remind.Payload
    REMIND_DELIVER = Remind.DeliverPayload
    LFG_ = LFG.Payload

    @property
    def channel_id(self) -> int:
        """Return the channel used to partition and route this event."""
        return self.payload.channel_id
