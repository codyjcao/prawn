#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Dispatcher",)

from typing import Protocol


class Dispatcher[TEvent](Protocol):
    async def dispatch(self, event: TEvent) -> None: ...
