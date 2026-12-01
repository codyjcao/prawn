#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("InteractionBackedReplyable",)

import logging

import discord

from prawn.protocols import Replyable

from .MessageableChannelFetcher import MessageableChannelFetcher

logger = logging.getLogger(__name__)


class InteractionBackedReplyable(Replyable):
    def __init__(
        self, 
        interaction: discord.Interaction,
        channel_fetcher: MessageableChannelFetcher | None = None,
    ):
        self.__interaction = interaction
        self.__channel_fetcher = channel_fetcher

    async def reply(self, message: str) -> None:
        if not self.__interaction.is_expired():
            logger.debug(
                "Replying through interaction follow-up interaction_id=%d",
                self.__interaction.id,
            )
            await self.__interaction.followup.send(message)
            return
        if self.__channel_fetcher is None:
            logger.warning(
                "Dropping reply for expired interaction without channel "
                "fetcher interaction_id=%d",
                self.__interaction.id,
            )
            return
        if self.__interaction.channel_id is None:
            logger.warning(
                "Dropping reply for expired interaction without channel id "
                "interaction_id=%d",
                self.__interaction.id,
            )
            return

        logger.info(
            "Falling back to channel reply interaction_id=%d channel_id=%d",
            self.__interaction.id,
            self.__interaction.channel_id,
        )
        channel = await self.__channel_fetcher.fetch(
            self.__interaction.channel_id
        )

        await channel.send(message)
