#!/usr/bin/env python
# -*- coding: utf-8 -*-

from discord.abc import Messageable
import discord

from prawn.sessions import LanguageModelSession
from prawn.tools import FetchMessageHistoryTool
from prawn.discord.adapters import DiscordHistoricalMessageChannel
from prawn.primitives import ResponderResult
from prawn.discord.DiscordResponse import DiscordResponse
from prawn.discord.DiscordEvent import DiscordEvent


class SummarizeResponder:
    @staticmethod
    async def respond(
        interaction: discord.Interaction,
        channel: Messageable | None,
        author: str,
        timeframe: str | None,
        session: LanguageModelSession,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        if channel is None:
            return ResponderResult(
                response=DiscordResponse(
                    interaction=interaction,
                    response_type=DiscordResponse.ResponseType.REPLY(
                        "Channel does not have message history."
                    )
                )
            )

        speaker = author or "`NO AUTHOR`"

        history_tool = FetchMessageHistoryTool(
            channel=DiscordHistoricalMessageChannel(channel)
        )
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
                interaction=interaction,
                response_type=DiscordResponse.ResponseType.\
                    REPLY(response_text)
            )
        )
