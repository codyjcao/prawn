#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Protocol


class AsyncPushable[Item](Protocol):
    async def push(self, item: Item): ...
