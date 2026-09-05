#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordChannelSendable",)

from discord.abc import Messageable

from prawn.protocols import Sendable, Fetchable


class DiscordChannelSendable(Sendable):
    def __init__(
        self, 
        channel_id: int, 
        channel_fetcher: Fetchable[Messageable, int]
    ):
        self.__channel_id = channel_id
        self.__channel_fetcher = channel_fetcher

    async def send(self, message: str) -> None:
        channel = await self.__channel_fetcher.fetch(self.__channel_id)
        await channel.send(message)
