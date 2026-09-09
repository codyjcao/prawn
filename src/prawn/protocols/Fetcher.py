#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Fetcher",)

from typing import Protocol, Hashable


class Fetcher[Item, Identifier: Hashable](Protocol):
    """Fetcher[Item, Identifier: Hashable] to represent fetching capabilities"""
    async def fetch(self, id: Identifier) -> Item: ...