#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AsyncQueue",)

from typing import Protocol

from .AsyncPuttable import AsyncPuttable
from .AsyncGettable import AsyncGettable


class AsyncQueue[Item](AsyncPuttable[Item], AsyncGettable[Item], Protocol):
    """Anything supporting both `put` and `get`, e.g. asyncio.Queue -
    structurally satisfied without any adapter."""
