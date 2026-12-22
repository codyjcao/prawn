#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Replyable",)

from typing import Protocol


class Replyable(Protocol):
    async def reply(self, message: str) -> None: ...
