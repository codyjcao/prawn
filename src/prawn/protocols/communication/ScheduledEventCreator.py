#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduledEventCreator",)

from datetime import datetime
from typing import Protocol


class ScheduledEventCreator[TLocation](Protocol):
    async def create_scheduled_event(
        self,
        name: str,
        description: str | None,
        start_time: datetime,
        end_time: datetime,
        location: TLocation,
    ) -> None: ...
