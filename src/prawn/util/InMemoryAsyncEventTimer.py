#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("InMemoryAsyncEventTimer",)

from typing import Callable, Awaitable
from datetime import datetime
import asyncio
import logging

logger = logging.getLogger(__name__)


class InMemoryAsyncEventTimer[TEvent]:
    def __init__(
        self,
        handle_event: Callable[[TEvent], Awaitable[None]],
        pending_events: tuple[tuple[datetime, TEvent], ...] = (),
    ):
        self.__handle_event = handle_event
        self.__load_pending_events(pending_events)

    """ CALLABLE """
    async def enqueue_at(self, event_time: datetime, event: TEvent) -> None:
        sleep_time = event_time - datetime.now()
        await asyncio.sleep(sleep_time.total_seconds())
        await self.__handle_event(event)

    """ INITIALIZATION """
    def __load_pending_events(
        self, 
        events: tuple[tuple[datetime, TEvent], ...]
    ) -> None:
        logger.info(f"Loading {len(events)} pending events...")
        _ = (asyncio.create_task(self.enqueue_at(event_time, event))
                                 for event_time, event in events)
