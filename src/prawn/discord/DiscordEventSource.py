#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventSource",)

from typing import AsyncIterable, AsyncIterator

import discord
from discord.ext import commands

from prawn.protocols import AsyncQueue

from .commands import (
    AskCommandBuilder,
    LFGCommandBuilder,
    RemindCommandBuilder,
    ScheduleCommandBuilder,
    SummarizeCommandBuilder,
)
from .DiscordEvent import DiscordEvent, LFGReactionPayload


class DiscordEventSource(AsyncIterable[DiscordEvent]):
    """Registers Discord inputs and exposes them as an async event stream."""

    def __init__(
        self,
        bot: commands.Bot,
        event_queue: AsyncQueue[DiscordEvent],
    ):
        self.__bot = bot
        self.__event_queue = event_queue
        self.__register_handlers()

    async def __aiter__(self) -> AsyncIterator[DiscordEvent]:
        while True:
            yield await self.__event_queue.get()

    def __register_handlers(self) -> None:
        command_builders = (
            SummarizeCommandBuilder,
            AskCommandBuilder,
            ScheduleCommandBuilder,
            RemindCommandBuilder,
            LFGCommandBuilder,
        )
        for command_builder in command_builders:
            command_builder.build(self.__bot.tree, self.__event_queue)

        @self.__bot.event
        async def on_raw_reaction_add(
            payload: discord.RawReactionActionEvent,
        ) -> None:
            if payload.emoji.name != "👍":
                return
            if payload.member is None or payload.member.bot:
                return

            await self.__event_queue.put(
                DiscordEvent(
                    channel_id=payload.channel_id,
                    event_type=DiscordEvent.EventType.LFG_REACTION(
                        LFGReactionPayload(
                            payload.message_id, payload.user_id
                        )
                    ),
                )
            )
