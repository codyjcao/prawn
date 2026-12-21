#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteSummarizeDelegate",)

import logging
from typing import Any

import discord

from prawn_discord.adapters import (
    ChannelBackedHistoryFetchable,
    MessageableChannelFetcher,
)
from prawn_discord.sessions.DiscordSessionFactory import DiscordSessionFactory
from prawn_discord.DiscordEvent import Author
from prawn_discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler
from prawn.primitives import LanguageModel
from prawn.protocols import Replyable
from prawn.tools import FetchMessageHistoryTool

logger = logging.getLogger(__name__)


class ConcreteSummarizeDelegate(DiscordQueuedEventHandler.SummarizeDelegate):
    def __init__(
        self,
        session_factory: DiscordSessionFactory,
        channel_fetcher: MessageableChannelFetcher,
    ):
        self.__session_factory = session_factory
        self.__channel_fetcher = channel_fetcher

    async def summarize(
        self,
        channel_id: int,
        author: Author,
        timeframe: str | None,
        reply_target: Replyable,
    ) -> None:
        logger.info(
            "Handling summarize request channel_id=%d "
            "explicit_timeframe=%s",
            channel_id,
            timeframe is not None,
        )
        try:
            channel = await self.__channel_fetcher.fetch(channel_id)
        except (ValueError, discord.DiscordException):
            logger.warning(
                "Cannot summarize channel without message history "
                "channel_id=%d",
                channel_id,
            )
            await reply_target.reply(
                "Channel does not have message history."
            )
            return

        session = self.__session_factory()
        history_tool = FetchMessageHistoryTool(
            ChannelBackedHistoryFetchable(channel)
        )
        requested_timeframe = timeframe or (
            "not specified; use your judgment and default to approximately "
            "the last hour"
        )

        await session.input(
            f"[{author.display_name or 'NO AUTHOR'} ({author.id})] "
            "Summarize recent activity in this channel. "
            f"Requested timeframe: {requested_timeframe}. "
            "Call fetch_message_history with a duration and unit matching "
            "that timeframe, then summarize the messages. Keep it short."
        )

        async def call_tool(
            name: str,
            args: dict[str, Any],
        ) -> LanguageModel.Tool.Result:
            if name != history_tool.name:
                raise ValueError(f"{name} is not an available tool")
            return await history_tool.execute(args)

        response = await session.respond(
            tool_caller=call_tool,
            tools=[history_tool],
        )
        await reply_target.reply(response.text)
        logger.info("Completed summarize request channel_id=%d", channel_id)
