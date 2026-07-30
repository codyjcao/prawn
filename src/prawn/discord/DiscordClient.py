#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordClient",)

from typing import Self, AsyncIterable, AsyncIterator
import asyncio
import logging

import discord
from discord.ext import commands
from discord import app_commands

from prawn.protocols import AsyncPushable, Connectable

from .commands import (
    summarize as _summarize,
    schedule as _schedule,
    ask as _ask,
)
from .DiscordEvent import DiscordEvent, ScheduleResponse, ScheduleRequest

logger = logging.getLogger(__name__)


class DiscordClient(
    AsyncIterable[DiscordEvent], 
    AsyncPushable[DiscordEvent],
    Connectable,
):
    def __init__(
        self, 
        intents: discord.Intents,
        bot_token: str, 
        name: str = "PrawnAI",
        guild_id: int | None = None
    ):
        self.__bot: commands.Bot = commands.Bot(
            command_prefix="", intents=intents
        )
        self.__bot_token = bot_token
        self.__start_task: asyncio.Task | None = None
        self.__queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
        self.__synced = False
        self.__name = name
        self.__guild = discord.Object(id=guild_id) if guild_id else None

        self._register_handlers()

    async def __aiter__(self) -> AsyncIterator[DiscordEvent]:
        if self.__start_task is None:
            raise ValueError("connect() must be called first")
        while True:
            yield await self.__queue.get()

    async def push(self, item: DiscordEvent):
        match item.type:
            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.REPLY,
                payload=reply
            ):
                await item._backing_interaction.followup.send(reply)
            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.SCHEDULED,
                payload=schedule_response
            ):
                scheduled_event = await self.__push_scheduled_event(
                    schedule_response
                )
                await item._backing_interaction.followup.send(
                    f"Scheduled **{scheduled_event.name}** — "
                    f"{scheduled_event.url}"
                )
            case _:
                logger.error(
                    "send_item does not support outbound events of type %s",
                    item.type.name,
                )
                raise ValueError(
                    f"send_item does not support outbound "
                    f"events of type {item.type.name}"
                )
    
    @property
    def bot(self) -> commands.Bot:
        if self.__start_task is None:
            raise ValueError(
                "connect() must be called first before accessing bot"
            )
        return self.__bot

    async def connect(self) -> None:
        self.__start_task = asyncio.create_task(
            self.__bot.start(self.__bot_token)
        )
        ready_task = asyncio.create_task(self.__bot.wait_until_ready())

        done, _ = await asyncio.wait(
            {ready_task, self.__start_task}, 
            return_when=asyncio.FIRST_COMPLETED
        )

        if ready_task in done:
            return

        # self._start_task finished before the bot ever became ready -
        # either it raised (e.g. bad token) or the connection ended
        # unexpectedly early.
        ready_task.cancel()
        self.__start_task.result()
        raise RuntimeError("Discord connection ended before becoming ready")

    async def close(self) -> None:
        if self.__start_task is None:
            return
        await self.__bot.close()
        await self.__start_task

    async def __aenter__(self) -> Self:
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    def _register_handlers(self) -> None:
        @self.__bot.tree.command(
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
            await _summarize(interaction, timeframe, self.__queue)

        @self.__bot.tree.command(
                name="ask", description="Ask the bot something"
            )
        @app_commands.describe(question="What to ask")
        async def ask(
            interaction: discord.Interaction, question: str
        ) -> None:
            await _ask(interaction, question, self.__queue)

        @self.__bot.tree.command(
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
                self.__queue
            )

        @self.__bot.event
        async def on_ready() -> None:
            # on_ready can fire again on reconnect; tree.sync() is
            # rate-limited, so only do it once per process.
            if not self.__synced:
                await self.__bot.tree.sync(guild=self.__guild)
                self.__synced = True
            logger.info("[%s] connected as %s", self.__name, self.__bot.user)

    async def __push_scheduled_event(
        self, 
        response: ScheduleResponse
    ) -> discord.ScheduledEvent:
        guild = await self.__bot.fetch_guild(response.guild_id)
        output = response.output
        match response.location:
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.STAGE,
                payload=channel
            ):
                return await guild.create_scheduled_event(
                    name=output.name,
                    description=output.description or "",
                    start_time=output.start_time,
                    end_time=output.end_time,
                    entity_type=discord.EntityType.stage_instance,
                    channel=channel,
                    privacy_level=discord.PrivacyLevel.guild_only,
                )
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.VOICE,
                payload=channel
            ):
                return await guild.create_scheduled_event(
                    name=output.name,
                    description=output.description or "",
                    start_time=output.start_time,
                    end_time=output.end_time,
                    entity_type=discord.EntityType.voice,
                    channel=channel,
                    privacy_level=discord.PrivacyLevel.guild_only,
                )
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.OTHER,
                payload=event_location
            ):
                return await guild.create_scheduled_event(
                    name=output.name,
                    description=output.description or "",
                    start_time=output.start_time,
                    end_time=output.end_time,
                    entity_type=discord.EntityType.external,
                    location=event_location,
                    privacy_level=discord.PrivacyLevel.guild_only,
                )
            case _:
                raise ValueError("Event not scheduled, unknown location type.")