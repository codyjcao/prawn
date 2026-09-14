#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("InMemoryAsyncEventTimer",)

from typing import Callable, Awaitable
from datetime import datetime
import asyncio
import logging

from prawn.protocols import EventTimer

logger = logging.getLogger(__name__)


class InMemoryAsyncEventTimer[TEvent](EventTimer[TEvent]):
    def __init__(
        self,
        handle_event: Callable[[TEvent], Awaitable[None]],
        pending_events: tuple[tuple[datetime, TEvent], ...] = (),
    ):
        self.__handle_event = handle_event
        self.__tasks: set[asyncio.Task[None]] = set()
        self.__load_pending_events(pending_events)

    """ CALLABLE """
    async def enqueue_at(self, event_time: datetime, event: TEvent) -> None:
        self.__start_timer(event_time, event)

    def __start_timer(self, event_time: datetime, event: TEvent) -> None:
        task = asyncio.create_task(self.__handle_at(event_time, event))
        self.__tasks.add(task)
        task.add_done_callback(self.__tasks.discard)
        
    async def __handle_at(self, event_time: datetime, event: TEvent) -> None:
        now = datetime.now(event_time.tzinfo)
        sleep_seconds = max((event_time - now).total_seconds(), 0)
        await asyncio.sleep(sleep_seconds)
        await self.__handle_event(event)

    """ INITIALIZATION """
    def __load_pending_events(
        self,
        events: tuple[tuple[datetime, TEvent], ...]
    ) -> None:
        logger.info("Loading %d pending events...", len(events))
        for event_time, event in events:
            self.__start_timer(event_time, event)
