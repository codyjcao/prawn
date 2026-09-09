#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduledEventCreator",)

from typing import Protocol

from datetime import datetime


class ScheduledEventCreator[TLocation](Protocol):
    async def create_scheduled_event(
        self,
        name: str,
        description: str | None,
        start_time: datetime,
        end_time: datetime,
        location: TLocation,
    ) -> None: ...
