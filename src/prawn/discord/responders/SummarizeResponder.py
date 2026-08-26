#!/usr/bin/env python
# -*- coding: utf-8 -*-

import discord
from discord.abc import Messageable

from prawn.tools import FetchMessageHistoryTool
from prawn.discord.adapters import (
    DiscordHistoricalMessageChannel,
    MessageableChannelFetcher,
)
from prawn.discord.DiscordSessionFactory import DiscordSessionFactory
from prawn.primitives import Responder, ResponderResult
from prawn.discord.DiscordResponse import DiscordResponse
from prawn.discord.DiscordEvent import DiscordEvent

from .DiscordInvocation import DiscordInvocation


class SummarizeResponder(Responder[DiscordEvent, DiscordResponse]):
    def __init__(
        self,
        session_factory: DiscordSessionFactory,
        channel_fetcher: MessageableChannelFetcher,
    ):
        self.__session_factory = session_factory
        self.__channel_fetcher = channel_fetcher

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        match event.type:
            case event.EventType(
                kind=event.EventType.SUMMARIZE_TIMEFRAME,
                payload=timeframe,
            ):
                pass
            case _:
                raise ValueError(
                    "SummarizeResponder received a non-SUMMARIZE event"
                )

        invocation = DiscordInvocation.from_event(event)
        channel = await self.__fetch_channel(event.channel_id)
        if channel is None:
            return ResponderResult(
                response=DiscordResponse(
                    interaction=invocation.interaction,
                    response_type=DiscordResponse.ResponseType.REPLY(
                        "Channel does not have message history."
                    )
                )
            )

        speaker = invocation.author_name or "`NO AUTHOR`"

        history_tool = FetchMessageHistoryTool(
            channel=DiscordHistoricalMessageChannel(channel)
        )
        session = self.__session_factory()
        timeframe = timeframe or (
            "not specified - use your judgment, default to the last "
            "hour or so"
        )

        await session.input(
            f"[{speaker}] Summarize recent activity in this channel. "
            f"Requested timeframe: {timeframe}. Call fetch_message_history "
            "with a duration/unit matching that timeframe, then summarize "
            "the messages. Keep it short."
        )
        response_text = await session.respond(
            tool_caller=lambda _name, args: history_tool.execute(args),
            tools=[history_tool],
        )

        return ResponderResult(
            response=DiscordResponse(
                interaction=invocation.interaction,
                response_type=DiscordResponse.ResponseType.\
                    REPLY(response_text)
            )
        )

    async def __fetch_channel(self, channel_id: int) -> Messageable | None:
        try:
            return await self.__channel_fetcher.fetch(channel_id)
        except (ValueError, discord.DiscordException):
            return None
