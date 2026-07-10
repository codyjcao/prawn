#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Protocol, AsyncIterator, Any
from datetime import datetime


class Event(Protocol):
    @property
    def type(self) -> str: ...

    @property
    def timestamp(self) -> datetime: ...

    @property
    def data(self) -> Any: ...


class EventSource[TypedEvent: Event](Protocol):
    @property
    def name(self) -> str: ...

    def events(self) -> AsyncIterator[TypedEvent]: ...

    async def send_outbound_event(
        self, outbound_event: TypedEvent
    ) -> None: ...


class EventHandler[TypedEvent: Event](Protocol):
    async def handle(self, event: TypedEvent) -> TypedEvent | None: ...