#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("EventTimer",)

from typing import Protocol
from datetime import datetime


class EventTimer[TEvent](Protocol):
    async def enqueue_at(self, event_time: datetime, event: TEvent) -> None:
        ...