#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AsyncGettable",)

from typing import Protocol


class AsyncGettable[Item](Protocol):
    async def get(self) -> Item: ...
