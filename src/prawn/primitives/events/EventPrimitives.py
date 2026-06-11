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


class EventSource(Protocol):
    @property
    def name(self) -> str: ...

    def events(self) -> AsyncIterator[Event]: ...

    async def send_event(self, event: Event) -> None: ...
