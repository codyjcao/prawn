#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Responder", "ResponderResult", "ScheduledEvent")

from dataclasses import dataclass
from datetime import timedelta
from typing import Hashable, Protocol


@dataclass(frozen=True)
class ScheduledEvent[Event]:
    """An event to be redelivered through the pipeline after `delay`.
    `key` identifies the schedule for later cancellation (e.g. via
    ResponderResult.cancel)."""
    key: Hashable
    event: Event
    delay: timedelta


@dataclass(frozen=True)
class ResponderResult[Event, Response]:
    response: Response | None = None
    schedule: tuple[ScheduledEvent[Event], ...] = ()
    cancel: tuple[Hashable, ...] = ()


class Responder[Event, Response](Protocol):
    async def respond(
        self, 
        event: Event
    ) -> ResponderResult[Event, Response]: ...
