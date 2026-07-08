#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Protocol, AsyncIterator
from datetime import datetime


class Event[DataType](Protocol):
    @property
    def kind(self) -> str: ...

    @property
    def timestamp(self) -> datetime: ...

    @property
    def data(self) -> DataType: ...

    @property
    def id(self) -> str: ...


class EventSource[TypedEvent: Event](Protocol):
    @property
    def name(self) -> str: ...

    def events(self) -> AsyncIterator[TypedEvent]: ...

    async def send_outbound_event(
        self, outbound_event: TypedEvent
    ) -> None: ...


class EventHandler[TypedEvent: Event](Protocol):
    async def handle(self, event: TypedEvent) -> TypedEvent | None: ...