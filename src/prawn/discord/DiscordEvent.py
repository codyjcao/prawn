#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEvent",)


from typing import NamedTuple
from datetime import datetime, timezone

import discord

from prawn.primitives import Event
from prawn.util import TaggedEnum


class SummarizeCommandInvocation(NamedTuple):
    class Content(NamedTuple):
        timeframe: str | None
    interaction: discord.Interaction
    content: Content


class AskCommandInvocation(NamedTuple):
    class Content(NamedTuple):
        question: str
    interaction: discord.Interaction
    content: Content


class InteractionReplyPayload(NamedTuple):
    class Content(NamedTuple):
        text: str
    interaction: discord.Interaction
    content: Content


class DiscordEvent(Event):
    class Data(NamedTuple):
        class Content(TaggedEnum):
            REPLY = InteractionReplyPayload.Content
            SUMMARIZE = SummarizeCommandInvocation.Content
            ASK = AskCommandInvocation.Content

        content: Content
        author_id: int | None
        author_name: str | None
        guild_id: int | None

    class BackingItem(TaggedEnum):
        SUMMARIZE_COMMAND = SummarizeCommandInvocation
        ASK_COMMAND = AskCommandInvocation
        INTERACTION_REPLY = InteractionReplyPayload

    def __init__(self, backing_item: BackingItem):
        self.__backing_item = backing_item

        # Every payload carries `.interaction`, so channel_id needs no
        # branching. It's cached here (like timestamp) because it's read
        # unconditionally on every event - routing/session lookup happens
        # before any payload content is touched.
        self.__channel_id = backing_item.item.interaction.channel_id

        # INTERACTION_REPLY's timestamp is "now" (when the reply is sent),
        # not the original interaction's creation time - the other cases
        # represent the moment the command was invoked.
        match backing_item.case:
            case self.BackingItem.INTERACTION_REPLY:
                self.__timestamp = datetime.now(timezone.utc)
            case _:
                self.__timestamp = backing_item.item.interaction.created_at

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
                case=self.BackingItem.SUMMARIZE_COMMAND, item=invocation
            ):
                interaction = invocation.interaction
                return self.Data(
                    content=self.Data.Content.SUMMARIZE(invocation.content),
                    author_id=interaction.user.id,
                    author_name=interaction.user.display_name,
                    guild_id=interaction.guild_id or None,
                )
            case self.BackingItem(
                case=self.BackingItem.ASK_COMMAND, item=invocation
            ):
                interaction = invocation.interaction
                return self.Data(
                    content=self.Data.Content.ASK(invocation.content),
                    author_id=interaction.user.id,
                    author_name=interaction.user.display_name,
                    guild_id=interaction.guild_id or None,
                )
            case self.BackingItem(
                case=self.BackingItem.INTERACTION_REPLY, item=payload
            ):
                return self.Data(
                    content=self.Data.Content.REPLY(payload.content),
                    author_id=None,
                    author_name=None,
                    guild_id=None,
                )
            case _:
                raise ValueError(
                    f"Unhandled backing item: {self.__backing_item}"
                )
