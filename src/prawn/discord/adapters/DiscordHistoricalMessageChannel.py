#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordHistoricalMessageChannel",)

from typing import AsyncIterator
from datetime import datetime
from discord.abc import Messageable

from prawn.protocols import HistoryFetchable

from .DiscordMessage import DiscordMessage


class DiscordHistoricalMessageChannel(HistoryFetchable[DiscordMessage]):
    def __init__(self, channel: Messageable):
        self.__channel = channel

    def fetch_history(
        self,
        limit: int | None,
        after: datetime | None = None,
        before: datetime | None = None,
        oldest_first: bool | None = True,
    ) -> AsyncIterator[DiscordMessage]:
        async def _history():
            async for message in self.__channel.history(
                limit=limit,
                before=before,
                after=after,
                oldest_first=oldest_first,
            ):
                yield DiscordMessage(message=message)
        return _history()