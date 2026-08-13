#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordClient",)

from typing import Self
import asyncio
import logging

import discord
from discord.ext import commands

from prawn.protocols import Connectable


logger = logging.getLogger(__name__)


class DiscordClient(Connectable):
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
        self.__synced = False
        self.__name = name
        self.__guild = discord.Object(id=guild_id) if guild_id else None

        self._register_handlers()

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

    async def sync(self) -> None:
        """Push the current command tree to Discord. Call this once all
        commands have been registered onto `bot.tree` (e.g. after
        constructing DiscordEventSource) - not before, or it'll sync an
        empty tree. Safe to call more than once; only syncs the first
        time, since tree.sync() is rate-limited."""
        if self.__synced:
            return
        await self.__bot.tree.sync(guild=self.__guild)
        self.__synced = True

    def _register_handlers(self) -> None:
        @self.__bot.event
        async def on_ready() -> None:
            logger.info("[%s] connected as %s", self.__name, self.__bot.user)