#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Any, Protocol
from datetime import datetime, timedelta, timezone
from enum import Enum

from prawn.primitives import LanguageModel
from prawn.protocols import HistoryFetchable, MessageProtocol

MAX_LOOKBACK = timedelta(days=7)
MAX_MESSAGES = 500
MAX_IMAGES = 8


class TimeUnit(str, Enum):
    MINUTES = "minutes"
    HOURS = "hours"
    DAYS = "days"


class TextWithImageUrls(Protocol):
    @property
    def text(self) -> str: ...

    @property
    def image_urls(self) -> tuple[str, ...]: ...


class FetchMessageHistoryTool(LanguageModel.Tool):
    def __init__(
        self,
        channel: HistoryFetchable[MessageProtocol[TextWithImageUrls]],
        *,
        before: datetime | None = None,
        max_lookback: timedelta = MAX_LOOKBACK,
        max_messages: int = MAX_MESSAGES,
    ):
        self.__channel = channel
        self.__before = before
        self.__max_lookback = max_lookback
        self.__max_messages = max_messages

    @property
    def name(self) -> str:
        return "fetch_message_history"

    @property
    def description(self) -> str:
        return (
            "Fetch message history from the current channel over "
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

    async def execute(self, args: dict[str, Any]) -> LanguageModel.Tool.Result:
        requested = timedelta(
            **{TimeUnit(args["unit"]).value: max(1, int(args["duration"]))}
        )
        reference_time = self.__before or datetime.now(timezone.utc)
        after = reference_time - min(
            requested, self.__max_lookback
        )

        messages = [
            message
            async for message in self.__channel.fetch_history(
                after=after,
                before=self.__before,
                oldest_first=True,
                limit=min(self.__max_messages, MAX_MESSAGES),
            )
        ]

        if not messages:
            return LanguageModel.Tool.Result(
                "No message history found in that time window."
            )

        text = "### Message History\n"
        text += "\n".join(
            f"{message.timestamp:%Y-%m-%d %H:%M} "
            f"[{message.author}] {message.content.text} "
            f"(image urls: {", ".join(message.content.image_urls)})"
            for message in messages
        )
        image_urls = tuple(
            url
            for message in messages
            for url in message.content.image_urls
        )[:MAX_IMAGES]

        return LanguageModel.Tool.Result(text, image_urls)
