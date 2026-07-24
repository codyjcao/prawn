#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventSource",)

import asyncio
from typing import AsyncIterator, Self

import discord
from discord import app_commands
from discord.ext import commands

from prawn.primitives import EventSource
from prawn.protocols import Connectable

from .DiscordEvent import DiscordEvent

from .commands import (
    summarize as _summarize,
    ask as _ask,
    schedule as _schedule,
)


class DiscordEventSource(EventSource[DiscordEvent], Connectable):
    def __init__(
        self,
        bot_token: str,
        *,
        intents: discord.Intents | None = None,
        name: str = "PrawnAI",
        guild_id: int | None = None,
    ) -> None:
        self._bot_token = bot_token
        self._name = name
        # A guild-scoped sync propagates instantly (good for dev); a global
        # sync (guild_id=None) propagates to every guild but can take up to
        # ~1hr to show up.
        self._guild = discord.Object(id=guild_id) if guild_id else None
        self._synced = False

        intents = intents or discord.Intents.default()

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

    async def send_outbound_event(self, outbound_event: DiscordEvent) -> None:
        match outbound_event.content:
            case DiscordEvent.EventType(
                case=DiscordEvent.EventType.REPLY,
                item=reply
            ):
                await outbound_event._backing_interaction.followup.send(
                    reply
                )
            case DiscordEvent.EventType(
                case=DiscordEvent.EventType.SCHEDULED,
                item=scheduled_event
            ):
                await outbound_event._backing_interaction.followup.send(
                    f"Scheduled **{scheduled_event.name}** — "
                    f"{scheduled_event.url}"
                )
            case _:
                raise ValueError(
                    f"send_outbound_event does not support outbound "
                    f"events of type {outbound_event.content.case.name}"
                )

    def _register_handlers(self) -> None:
        @self._bot.tree.command(
            name="summarize", description="Summarize recent channel activity"
        )
        @app_commands.describe(
            timeframe=(
                "How far back to look, e.g. '2 hours' or '10m' (optional)"
            )
        )
        async def summarize(
            interaction: discord.Interaction, timeframe: str | None = None
        ) -> None:
            await _summarize(interaction, timeframe, self._queue)

        @self._bot.tree.command(
                name="ask", description="Ask the bot something"
            )
        @app_commands.describe(question="What to ask")
        async def ask(
            interaction: discord.Interaction, question: str
        ) -> None:
            await _ask(interaction, question, self._queue)

        @self._bot.tree.command(
            name="schedule", description="Schedule an event"
        )
        @app_commands.describe(
            what="What the event is, e.g. 'movie night'",
            when=(
                "When it should happen, e.g. 'next friday at 8pm' or "
                "'in 2 hours'"
            ),
            channel=(
                "Which voice/stage channel to host it in (omit if using "
                "`location`)"
            ),
            location=(
                "Somewhere else it's happening, e.g. 'Alice's place' "
                "(omit if using `channel`)"
            ),
            description="Optional extra details for the event (optional)",
        )
        async def schedule(
            interaction: discord.Interaction,
            what: str,
            when: str,
            channel: discord.VoiceChannel | discord.StageChannel | None = None,
            location: str | None = None,
            description: str | None = None,
        ) -> None:
            await _schedule(
                interaction, what, when, channel, location, description,
                self._queue
            )

        @self._bot.event
        async def on_ready() -> None:
            # on_ready can fire again on reconnect; tree.sync() is
            # rate-limited, so only do it once per process.
            if not self._synced:
                await self._bot.tree.sync(guild=self._guild)
                self._synced = True
            print(f"[{self._name}] connected as {self._bot.user}")
