#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Protocol, Any
from datetime import datetime


class Event(Protocol):
    @property
    def timestamp(self) -> datetime: ...

    @property
    def content(self) -> Any: ...


class EventHandler[TypedEvent: Event](Protocol):
    async def handle(self, event: TypedEvent) -> TypedEvent | None: ...