#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventRegistrar",)

from typing import Awaitable, Callable

from discord.ext import commands

from .commands.builders import (
    AskCommandBuilder,
    RemindCommandBuilder,
    ScheduleCommandBuilder,
    SummarizeCommandBuilder,
)
from .DiscordEvent import DiscordEvent


class DiscordEventRegistrar:
    """Registers Discord inputs with an asynchronous event handler."""

    def __init__(
        self,
        bot: commands.Bot,
        handler: Callable[[DiscordEvent], Awaitable[None]],
    ):
        self.__handler = handler
        self.__register_handlers(bot)

    def __register_handlers(self, bot: commands.Bot) -> None:
        command_builders = (
            SummarizeCommandBuilder,
            AskCommandBuilder,
            ScheduleCommandBuilder,
            RemindCommandBuilder,
        )
        for command_builder in command_builders:
            command_builder.build(bot.tree, self.__handler)
