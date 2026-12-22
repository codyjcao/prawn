#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("EventTimer",)

from datetime import datetime
from typing import Protocol


class EventTimer[TEvent](Protocol):
    async def enqueue_at(self, event_time: datetime, event: TEvent) -> None: ...
