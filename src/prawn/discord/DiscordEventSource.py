#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventSource",)

import asyncio
from typing import AsyncIterator, Self

import discord
from discord.ext import commands

from prawn.primitives import EventSource
from prawn.protocols import Connectable

from .DiscordEvent import DiscordEvent


class DiscordEventSource(EventSource[DiscordEvent], Connectable):
    def __init__(
        self,
        bot_token: str,
        *,
        intents: discord.Intents | None = None,
        name: str = "PrawnAssistant",
    ) -> None:
        self._bot_token = bot_token
        self._name = name

        # must be enabled in the developer portal as well
        # required to receive message events
        intents = intents or discord.Intents.default()
        intents.message_content = True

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
        self, outbound_event: DiscordEvent
    ) -> None:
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
            if not message.content.startswith("!prawn "):
                return

            event = DiscordEvent(
                DiscordEvent.BackingItem.MESSAGE_CREATE(message)
            )
            await self._queue.put(event)

        @self._bot.event
        async def on_ready() -> None:
            print(f"[{self._name}] connected as {self._bot.user}")
