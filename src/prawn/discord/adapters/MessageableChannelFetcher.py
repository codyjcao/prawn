#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("MessageableChannelFetcher",)

from discord.ext import commands
from discord.abc import Messageable

from prawn.protocols import Fetchable


class MessageableChannelFetcher(Fetchable[Messageable, int]):
    def __init__(self, bot: commands.Bot):
        self.__bot = bot

    async def fetch(self, id: int) -> Messageable:
        channel = self.__bot.get_channel(id)
        if channel is None:
            channel = await self.__bot.fetch_channel(id)

        if not isinstance(channel, Messageable):
            raise ValueError("Channel does not have messages")

        return channel
