#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Schedulable",)

from typing import Protocol

from datetime import datetime


class Schedulable[TLocation](Protocol):
    async def schedule(
        self,
        name: str,
        description: str | None,
        start_time: datetime,
        end_time: datetime,
        location: TLocation,
    ) -> None: ...
