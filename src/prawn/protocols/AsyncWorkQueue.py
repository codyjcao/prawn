#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AsyncWorkQueue",)

from typing import Protocol

from .AsyncGettable import AsyncGettable


class AsyncWorkQueue[Item](AsyncGettable[Item], Protocol):
    """An async source whose retrieved work can be acknowledged."""

    def task_done(self) -> None: ...
