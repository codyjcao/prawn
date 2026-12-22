#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Sendable",)

from typing import Protocol


class Sendable(Protocol):
    async def send(self, message: str) -> None: ...
