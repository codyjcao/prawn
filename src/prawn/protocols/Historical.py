#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Historical",)

from typing import Protocol, AsyncIterator
from datetime import datetime


class Historical[HistoricalItem](Protocol):
    def history(
        self,
        limit: int | None,
        after: datetime | None = None,
        before: datetime | None = None,
        oldest_first: bool | None = True,
    ) -> AsyncIterator[HistoricalItem]:
        ...