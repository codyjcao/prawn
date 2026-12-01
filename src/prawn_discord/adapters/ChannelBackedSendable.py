#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ChannelBackedSendable",)

from discord.abc import Messageable

from prawn.protocols import Sendable, Fetcher


class ChannelBackedSendable(Sendable):
    def __init__(
        self, 
        channel_id: int, 
        channel_fetcher: Fetcher[Messageable, int]
    ):
        self.__channel_id = channel_id
        self.__channel_fetcher = channel_fetcher

    async def send(self, message: str) -> None:
        channel = await self.__channel_fetcher.fetch(self.__channel_id)
        await channel.send(message)
