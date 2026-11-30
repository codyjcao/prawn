#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PrawnClient",)

import asyncio
import logging
from typing import Self

import discord
from discord.ext import commands

from prawn.protocols import Connectable

logger = logging.getLogger(__name__)


class PrawnClient(Connectable):
    """Owns the Discord connection lifecycle and command-tree sync."""

    def __init__(
        self,
        intents: discord.Intents,
        token: str,
        name: str = "PrawnAI",
        guild_id: int | None = None,
    ):
        self.__bot = commands.Bot(command_prefix="", intents=intents)
        self.__token = token
        self.__name = name
        self.__guild = discord.Object(id=guild_id) if guild_id else None
        self.__start_task: asyncio.Task[None] | None = None
        self.__synced = False

        self.__register_handlers()

    @property
    def bot(self) -> commands.Bot:
        """Return the bot so adapters can be wired before connection."""
        return self.__bot

    async def connect(self) -> None:
        await self.start()

    async def close(self) -> None:
        await self.stop()

    async def start(self) -> None:
        if self.__start_task is not None:
            return

        logger.info("Starting %s...", self.__name)
        start_task = asyncio.create_task(self.__bot.start(self.__token))
        self.__start_task = start_task
        ready_task = asyncio.create_task(self.__bot.wait_until_ready())

        try:
            done, _ = await asyncio.wait(
                {ready_task, start_task},
                return_when=asyncio.FIRST_COMPLETED,
            )

            if start_task in done:
                start_task.result()
                raise RuntimeError(
                    "Discord connection ended before becoming ready"
                )

            await self.sync()
            logger.info("%s is ready.", self.__name)
        except BaseException:
            if not ready_task.done():
                ready_task.cancel()
                await asyncio.gather(ready_task, return_exceptions=True)
            if not start_task.done():
                await self.__bot.close()
                await asyncio.gather(start_task, return_exceptions=True)
            self.__start_task = None
            raise

    async def stop(self) -> None:
        start_task = self.__start_task
        if start_task is None:
            return

        logger.info("Stopping %s...", self.__name)
        try:
            await self.__bot.close()
            await start_task
        finally:
            self.__start_task = None
        logger.info("%s stopped.", self.__name)

    async def sync(self) -> None:
        if self.__synced:
            return
        if self.__guild is not None:
            self.__bot.tree.copy_global_to(guild=self.__guild)
        await self.__bot.tree.sync(guild=self.__guild)
        self.__synced = True
        logger.info("%s command tree synced.", self.__name)

    async def __aenter__(self) -> Self:
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.stop()

    def __register_handlers(self) -> None:
        @self.__bot.event
        async def on_ready() -> None:
            logger.info("[%s] connected as %s", self.__name, self.__bot.user)
