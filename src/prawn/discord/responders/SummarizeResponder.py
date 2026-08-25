#!/usr/bin/env python
# -*- coding: utf-8 -*-

from discord.abc import Messageable

from prawn.sessions import LanguageModelSession
from prawn.tools import FetchMessageHistoryTool
from prawn.discord.adapters import DiscordHistoricalMessageChannel
from prawn.primitives import ResponderResult
from prawn.discord.DiscordResponse import DiscordResponse
from prawn.discord.DiscordEvent import DiscordEvent

from .DiscordInvocation import DiscordInvocation


class SummarizeResponder:
    @staticmethod
    async def respond(
        invocation: DiscordInvocation,
        timeframe: str | None,
        channel: Messageable | None,
        session: LanguageModelSession,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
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
