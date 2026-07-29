#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Fetchable",)

from typing import Protocol, Hashable


class Fetchable[Item, Identifier: Hashable](Protocol):
    async def fetch(self, id: Identifier) -> Item: ...