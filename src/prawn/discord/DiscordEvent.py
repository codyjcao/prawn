#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEvent",)


from typing import NamedTuple
from uuid import uuid4
from datetime import datetime, timezone

import discord

from prawn.primitives import EventPrimitive
from prawn.util import TaggedEnum


class DiscordEventData(NamedTuple):
    text: str
    attachment_urls: list[str]
    channel_id: str
    author_id: str | None
    guild_id: str | None


class DiscordOutboundPayload(NamedTuple):
    channel_id: str
    text: str
    reply_to_message_id: str | None = None


class DiscordEvent(EventPrimitive[DiscordEventData]):
    # DiscordEventData/DiscordOutboundPayload are defined at module level,
    # not nested here, because a nested TaggedEnum (BackingItem, below) can't
    # see sibling names declared earlier in the *same* enclosing class body —
    # only module globals and outer function scopes are visible to it. These
    # two assignments just re-expose the module-level types under the nicer
    # DiscordEvent.Data / DiscordEvent.OutboundPayload names.
    Data = DiscordEventData
    OutboundPayload = DiscordOutboundPayload

    class BackingItem(TaggedEnum):
        MESSAGE_CREATE = discord.Message
        MESSAGE_SEND = DiscordOutboundPayload

    def __init__(self, backing_item: BackingItem) -> None:
        self.__backing_item = backing_item

        match backing_item:
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_CREATE, item=message
            ):
                self.__id = str(message.id)
                self.__timestamp = message.created_at
            case self.BackingItem(case=self.BackingItem.MESSAGE_SEND):
                # No real Discord id/timestamp exists yet for an outbound
                # event before it's sent; these are local, provisional
                # values.
                self.__id = str(uuid4())
                self.__timestamp = datetime.now(timezone.utc)
            case _:
                raise ValueError(f"Unhandled backing item: {backing_item}")

    @property
    def _backing_item(self) -> BackingItem:
        return self.__backing_item

    @property
    def kind(self) -> str:
        return self.__backing_item.case.name

    @property
    def timestamp(self) -> datetime:
        return self.__timestamp

    @property
    def id(self) -> str:
        return self.__id

    @property
    def data(self) -> Data:
        match self.__backing_item:
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_CREATE, item=message
            ):
                return self.Data(
                    text=message.content,
                    attachment_urls=[a.url for a in message.attachments],
                    channel_id=str(message.channel.id),
                    author_id=str(message.author.id),
                    guild_id=str(message.guild.id) if message.guild else None,
                )
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_SEND, item=payload
            ):
                return self.Data(
                    text=payload.text,
                    attachment_urls=[],
                    channel_id=payload.channel_id,
                    author_id=None,
                    guild_id=None,
                )
            case _:
                raise ValueError(
                    f"Unhandled backing item: {self.__backing_item}"
                )
