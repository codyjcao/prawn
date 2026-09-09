#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PrawnEventSource",)

from typing import AsyncIterable, AsyncIterator

from discord.ext import commands

from prawn.protocols import AsyncQueue

from .commands import (
    AskCommandBuilder,
    RemindCommandBuilder,
    ScheduleCommandBuilder,
    SummarizeCommandBuilder,
)
from .PrawnEvent import PrawnEvent


class PrawnEventSource(AsyncIterable[PrawnEvent]):
    """Registers Discord inputs and exposes them as an async event stream."""

    def __init__(
        self,
        bot: commands.Bot,
        event_queue: AsyncQueue[PrawnEvent],
    ):
        self.__event_queue = event_queue
        self.__register_handlers(bot)

    async def __aiter__(self) -> AsyncIterator[PrawnEvent]:
        while True:
            yield await self.__event_queue.get()

    def __register_handlers(self, bot: commands.Bot) -> None:
        command_builders = (
            SummarizeCommandBuilder,
            AskCommandBuilder,
            ScheduleCommandBuilder,
            RemindCommandBuilder,
        )
        for command_builder in command_builders:
            command_builder.build(bot.tree, self.__event_queue)
