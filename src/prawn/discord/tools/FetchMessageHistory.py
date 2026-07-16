#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any

import discord

from prawn.primitives import LanguageModel

MAX_LOOKBACK = timedelta(days=7)
MAX_MESSAGES = 500


class TimeUnit(str, Enum):
    MINUTES = "minutes"
    HOURS = "hours"
    DAYS = "days"


class FetchMessageHistoryTool(LanguageModel.Tool):
    # Unlike StubResearchTool, this needs a live channel reference to call
    # .history() on, so it's constructed per-invocation with the
    # interaction's channel rather than being a shared, parameterless
    # singleton.
    def __init__(self, channel: discord.abc.Messageable):
        self.__channel = channel

    @property
    def name(self) -> str:
        return "fetch_message_history"

    @property
    def description(self) -> str:
        return (
            "Fetch message history from the current Discord channel over "
            "a lookback window, oldest-to-newest, to use as context for a "
            "summary. Choose duration/unit matching how far back the "
            "user asked to look (e.g. 'a couple hours' -> duration=2, "
            "unit=hours)."
        )

    @property
    def arguments(self) -> list[LanguageModel.Tool.Argument]:
        return [
            LanguageModel.Tool.Argument(
                name="duration",
                description="How far back to look, paired with `unit`",
                data_type=int,
                is_required=True,
            ),
            LanguageModel.Tool.Argument(
                name="unit",
                description="The unit `duration` is measured in",
                data_type=TimeUnit,
                is_required=True,
            ),
        ]

    async def execute(self, args: dict[str, Any]) -> str:
        requested = timedelta(
            **{TimeUnit(args["unit"]).value: max(1, int(args["duration"]))}
        )
        after = datetime.now(timezone.utc) - min(requested, MAX_LOOKBACK)

        messages = [
            message
            async for message in self.__channel.history(
                after=after, oldest_first=True, limit=MAX_MESSAGES
            )
            if not message.author.bot
        ]

        if not messages:
            return "No message history found in that time window."

        return "\n".join(
            f"[{message.author.display_name}] {message.content}"
            for message in messages
        )
