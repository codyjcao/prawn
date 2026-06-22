#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventSource", "DiscordEvent")

import asyncio
from datetime import datetime, timezone
from typing import NamedTuple, AsyncIterator, Self
from uuid import uuid4

import discord
from discord.ext import commands

from prawn.primitives import EventPrimitive, EventSourcePrimitive
from prawn.protocols import Connectable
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


class DiscordEventSource(EventSourcePrimitive[DiscordEvent], Connectable):
    def __init__(
        self,
        bot_token: str,
        *,
        intents: discord.Intents | None = None,
        name: str = "discord",
    ) -> None:
        self._bot_token = bot_token
        self._name = name

        intents = intents or discord.Intents.default()
        # Privileged intent, required to receive message text at all. Must
        # also be enabled manually for the bot application in the Discord
        # Developer Portal, or on_message will see an empty .content.
        intents.message_content = True

        # command_prefix is required by commands.Bot's constructor but
        # unused here: this adapter only deals in on_message/send_outbound_event,
        # never traditional prefix commands.
        self._bot = commands.Bot(command_prefix="!", intents=intents)
        self._queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
        self._start_task: asyncio.Task | None = None
        self._register_handlers()

    @property
    def name(self) -> str:
        return self._name

    async def connect(self) -> None:
        self._start_task = asyncio.create_task(
            self._bot.start(self._bot_token)
        )
        ready_task = asyncio.create_task(self._bot.wait_until_ready())

        done, _ = await asyncio.wait(
            {ready_task, self._start_task}, return_when=asyncio.FIRST_COMPLETED
        )

        if ready_task in done:
            return

        # self._start_task finished before the bot ever became ready -
        # either it raised (e.g. bad token) or the connection ended
        # unexpectedly early.
        ready_task.cancel()
        self._start_task.result()
        raise RuntimeError("Discord connection ended before becoming ready")

    async def close(self) -> None:
        if self._start_task is None:
            return
        await self._bot.close()
        await self._start_task

    async def __aenter__(self) -> Self:
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    def events(self) -> AsyncIterator[DiscordEvent]:
        if self._start_task is None:
            raise RuntimeError(
                "DiscordEventSource.events() called before connect()"
            )
        async def drain_queue() -> AsyncIterator[DiscordEvent]:
            while True:
                yield await self._queue.get()

        return drain_queue()

    async def send_outbound_event(
        self, outbound_event: EventPrimitive
    ) -> None:
        if not isinstance(outbound_event, DiscordEvent):
            raise ValueError(f"Incompatible event: {outbound_event!r}")

        match outbound_event._backing_item:
            case DiscordEvent.BackingItem(
                case=DiscordEvent.BackingItem.MESSAGE_SEND, item=payload
            ):
                channel = self._bot.get_channel(int(payload.channel_id))
                if channel is None:
                    channel = await self._bot.fetch_channel(
                        int(payload.channel_id)
                    )

                if payload.reply_to_message_id is not None:
                    reference = await channel.fetch_message(
                        int(payload.reply_to_message_id)
                    )
                    await reference.reply(payload.text)
                else:
                    await channel.send(payload.text)
            case _:
                raise ValueError(
                    f"send_outbound_event only supports MESSAGE_SEND events, "
                    f"got {outbound_event.kind}"
                )
            
    def _register_handlers(self) -> None:
        @self._bot.event
        async def on_message(message: discord.Message) -> None:
            if message.author.bot:
                return
            if message.guild is None:
                return

            event = DiscordEvent(
                DiscordEvent.BackingItem.MESSAGE_CREATE(message)
            )
            await self._queue.put(event)

        @self._bot.event
        async def on_ready() -> None:
            print(f"[{self._name}] connected as {self._bot.user}")
