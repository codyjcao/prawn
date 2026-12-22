#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AsyncPuttable",)

from typing import Protocol


class AsyncPuttable[Item](Protocol):
    async def put(self, item: Item) -> None: ...
