#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Protocol, AsyncIterator
from datetime import datetime


class EventPrimitive[DataType](Protocol):
    @property
    def kind(self) -> str: ...

    @property
    def timestamp(self) -> datetime: ...

    @property
    def data(self) -> DataType: ...

    @property
    def id(self) -> str: ...


class EventSourcePrimitive[TypedEvent: EventPrimitive](Protocol):
    @property
    def name(self) -> str: ...

    def events(self) -> AsyncIterator[TypedEvent]: ...

    async def send_outbound_event(
        self, outbound_event: TypedEvent
    ) -> None: ...


class EventHandlerPrimitive[TypedEvent: EventPrimitive](Protocol):
    async def handle(self, event: TypedEvent) -> TypedEvent | None: ...