#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordInteractionReplyable",)

import logging

import discord

from prawn.protocols import Replyable

from .MessageableChannelFetcher import MessageableChannelFetcher

logger = logging.getLogger(__name__)


class DiscordInteractionReplyable(Replyable):
    def __init__(
        self, 
        interaction: discord.Interaction,
        channel_fetcher: MessageableChannelFetcher | None = None,
    ):
        self.__interaction = interaction
        self.__channel_fetcher = channel_fetcher

    async def reply(self, message: str) -> None:
        if not self.__interaction.is_expired():
            await self.__interaction.followup.send(message)
            return
        if self.__channel_fetcher is None:
            return
        if self.__interaction.channel_id is None:
            return

        channel = await self.__channel_fetcher.fetch(
            self.__interaction.channel_id
        )

        await channel.send(message)
