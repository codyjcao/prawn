#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AsyncPushable",)

from typing import Protocol


class AsyncPushable[Item](Protocol):
    async def push(self, item: Item): ...
