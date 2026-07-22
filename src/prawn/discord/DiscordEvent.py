#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEvent",)


from datetime import datetime, timezone

import discord

from prawn.primitives import Event
from prawn.util import TaggedEnum


class DiscordEvent(Event):
    class EventType(TaggedEnum):
        REPLY = str
        SUMMARIZE_TIMEFRAME = str | None
        QUESTION = str

    def __init__(
        self,
        interaction: discord.Interaction,
        event_type: EventType,
    ):
        match event_type:
            case self.EventType(case=self.EventType.REPLY):
                self.__timestamp = datetime.now(timezone.utc)
            case _:
                self.__timestamp = interaction.created_at

        self.__backing_interaction = interaction
        self.__event_type = event_type

    @property
    def timestamp(self) -> datetime:
        return self.__timestamp

    @property
    def content(self) -> EventType:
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
