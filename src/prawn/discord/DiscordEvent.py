#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AskRequest", "DiscordEvent", "ScheduleRequest")

from datetime import datetime, timezone
from enum import Enum
from typing import NamedTuple
from tagged_enum import TaggedEnum

import discord


class AskRequest(NamedTuple):
    class Mode(str, Enum):
        GENERAL = "General"
        LOL = "League of Legends"
        VALORANT = "Valorant"
    question: str
    mode: Mode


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


class RemindDeliverPayload(NamedTuple):
    channel_id: int
    message: str


class LFGRequest(NamedTuple):
    game: str
    players: int
    note: str | None
    # minutes to wait for the party to fill before expiring; None means
    # "use the default" (resolved downstream, see DiscordEventRouter)
    wait_minutes: int | None


class LFGPostedPayload(NamedTuple):
    message_id: int
    game: str
    players: int
    note: str | None
    wait_minutes: int | None


class LFGReactionPayload(NamedTuple):
    message_id: int
    user_id: int


class LFGTimeoutPayload(NamedTuple):
    message_id: int


class DiscordEvent:
    """Inbound events, raised by a discord member's interaction with the
    bot (e.g. a slash command), or by the gateway/scheduler on the bot's
    own behalf (e.g. a reaction, or a scheduled timeout/delivery) — the
    latter have no backing interaction."""

    class EventType(TaggedEnum):
        SUMMARIZE = str | None # optional lookback window
        ASK = AskRequest
        SCHEDULE = ScheduleRequest
        REMIND = RemindRequest
        REMIND_DELIVER = RemindDeliverPayload
        LFG = LFGRequest
        LFG_POSTED = LFGPostedPayload
        LFG_REACTION = LFGReactionPayload
        LFG_TIMEOUT = LFGTimeoutPayload

    class Invocation(NamedTuple):
        interaction: discord.Interaction | None = None
        channel_id: int | None = None
        creator: str | None = None
        creator_id: int | None = None

    def __init__(
        self,
        event_type: EventType,
        interaction: discord.Interaction | None = None,
        channel_id: int | None = None,
    ):
        if channel_id is None:
            assert interaction is not None, (
                "channel_id is required when interaction is None"
            )
            channel_id = interaction.channel_id
        assert channel_id is not None

        self.__timestamp = (
            interaction.created_at if interaction is not None
            else datetime.now(timezone.utc)
        )
        self.__backing_interaction = interaction
        self.__event_type = event_type
        self.__channel_id = channel_id

    @property
    def invocation(self) -> Invocation:
        return self.Invocation(
            self.__backing_interaction, 
            self.__channel_id, 
            self.creator, 
            self.creator_id
        )

    @property
    def timestamp(self) -> datetime:
        return self.__timestamp

    @property
    def type(self) -> EventType:
        return self.__event_type

    @property
    def _backing_interaction(self) -> discord.Interaction | None:
        return self.__backing_interaction

    @property
    def __creator(self) -> tuple[str, int]: # name, id
        assert self.__backing_interaction is not None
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
        return self.__channel_id
