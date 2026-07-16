#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEvent",)


from typing import NamedTuple
from uuid import uuid4
from datetime import datetime, timezone

import discord

from prawn.primitives import Event
from prawn.util import TaggedEnum


class DiscordOutboundPayload(NamedTuple):
    channel_id: int
    text: str
    reply_to_message_id: int | None = None


class ResearchCommandInvocation(NamedTuple):
    interaction: discord.Interaction
    query: str


class SummarizeCommandInvocation(NamedTuple):
    interaction: discord.Interaction
    timeframe: str | None


class InteractionReplyPayload(NamedTuple):
    interaction: discord.Interaction
    text: str


class DiscordEvent(Event):
    class Data(NamedTuple):
        class Content(TaggedEnum):
            TEXT = str
            QUERY = str
            TIMEFRAME = str | None
        
        content: Content
        attachment_urls: list[str]
        author_id: int | None
        author_name: str | None
        guild_id: int | None

    class BackingItem(TaggedEnum):
        MESSAGE_CREATE = discord.Message
        MESSAGE_SEND = DiscordOutboundPayload
        RESEARCH_COMMAND = ResearchCommandInvocation
        SUMMARIZE_COMMAND = SummarizeCommandInvocation
        INTERACTION_REPLY = InteractionReplyPayload

    OutboundPayload = DiscordOutboundPayload

    def __init__(self, backing_item: BackingItem):
        self.__backing_item = backing_item

        # channel_id is cached here alongside timestamp because, like
        # timestamp, it's read unconditionally on every event (routing/
        # session lookup happens before any payload content is touched) -
        # unlike the rest of Data, which is only read when actually needed.
        match backing_item:
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_CREATE, item=message
            ):
                self.__timestamp = message.created_at
                self.__channel_id = message.channel.id
            case self.BackingItem(
                case=self.BackingItem.RESEARCH_COMMAND, item=invocation
            ):
                self.__timestamp = invocation.interaction.created_at
                self.__channel_id = invocation.interaction.channel_id
            case self.BackingItem(
                case=self.BackingItem.SUMMARIZE_COMMAND, item=invocation
            ):
                self.__timestamp = invocation.interaction.created_at
                self.__channel_id = invocation.interaction.channel_id
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_SEND, item=payload
            ):
                # No real Discord id/timestamp exists yet for an outbound
                # event before it's sent; these are local, provisional
                # values.
                self.__timestamp = datetime.now(timezone.utc)
                self.__channel_id = payload.channel_id
            case self.BackingItem(
                case=self.BackingItem.INTERACTION_REPLY, item=payload
            ):
                self.__timestamp = datetime.now(timezone.utc)
                self.__channel_id = payload.interaction.channel_id
            case _:
                raise ValueError(f"Unhandled backing item: {backing_item}")

    @property
    def _backing_item(self) -> BackingItem:
        return self.__backing_item

    @property
    def type(self) -> str:
        return self.__backing_item.case.name

    @property
    def timestamp(self) -> datetime:
        return self.__timestamp

    @property
    def channel_id(self) -> int:
        return self.__channel_id

    @property
    def data(self) -> Data:
        match self.__backing_item:
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_CREATE, item=message
            ):
                return self.Data(
                    content=self.Data.Content.TEXT(message.content),
                    attachment_urls=[a.url for a in message.attachments],
                    author_id=message.author.id,
                    author_name=message.author.display_name,
                    guild_id=message.guild.id if message.guild else None,
                )
            case self.BackingItem(
                case=self.BackingItem.MESSAGE_SEND, item=payload
            ):
                return self.Data(
                    content=self.Data.Content.TEXT(payload.text),
                    attachment_urls=[],
                    author_id=None,
                    author_name=None,
                    guild_id=None,
                )
            case self.BackingItem(
                case=self.BackingItem.RESEARCH_COMMAND, item=invocation
            ):
                interaction = invocation.interaction
                return self.Data(
                    content=self.Data.Content.QUERY(invocation.query),
                    attachment_urls=[],
                    author_id=interaction.user.id,
                    author_name=interaction.user.display_name,
                    guild_id=interaction.guild_id or None,
                )
            case self.BackingItem(
                case=self.BackingItem.SUMMARIZE_COMMAND, item=invocation
            ):
                interaction = invocation.interaction
                return self.Data(
                    content=self.Data.Content.TIMEFRAME(invocation.timeframe),
                    attachment_urls=[],
                    author_id=interaction.user.id,
                    author_name=interaction.user.display_name,
                    guild_id=interaction.guild_id or None,
                )
            case self.BackingItem(
                case=self.BackingItem.INTERACTION_REPLY, item=payload
            ):
                return self.Data(
                    content=self.Data.Content.TEXT(payload.text),
                    attachment_urls=[],
                    author_id=None,
                    author_name=None,
                    guild_id=None,
                )
            case _:
                raise ValueError(
                    f"Unhandled backing item: {self.__backing_item}"
                )
