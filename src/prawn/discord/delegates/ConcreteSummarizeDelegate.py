#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteSummarizeDelegate",)

from typing import Any

import discord

from prawn.discord.adapters import (
    ChannelBackedHistoryFetchable,
    MessageableChannelFetcher,
)
from prawn.discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler
from prawn.primitives import LanguageModel
from prawn.protocols import Replyable
from prawn.sessions import LanguageModelSession
from prawn.tools import FetchMessageHistoryTool


class ConcreteSummarizeDelegate(DiscordQueuedEventHandler.SummarizeDelegate):
    def __init__(
        self,
        session: LanguageModelSession,
        channel_fetcher: MessageableChannelFetcher,
    ):
        self.__session = session
        self.__channel_fetcher = channel_fetcher

    async def summarize(
        self,
        channel_id: int,
        timeframe: str | None,
        reply_target: Replyable,
    ) -> None:
        try:
            channel = await self.__channel_fetcher.fetch(channel_id)
        except (ValueError, discord.DiscordException):
            await reply_target.reply(
                "Channel does not have message history."
            )
            return

        history_tool = FetchMessageHistoryTool(
            ChannelBackedHistoryFetchable(channel)
        )
        requested_timeframe = timeframe or (
            "not specified; use your judgment and default to approximately "
            "the last hour"
        )

        await self.__session.input(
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

        response = await self.__session.respond(
            tool_caller=call_tool,
            tools=[history_tool],
        )
        await reply_target.reply(response)
