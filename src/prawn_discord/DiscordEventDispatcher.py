#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventDispatcher",)

import logging
from collections.abc import Awaitable, Callable

from prawn.event_workers import EventWorkerPool
from prawn.protocols import AsyncQueue, AsyncRunnable, Dispatcher

from .DiscordEvent import DiscordEvent, LFG

logger = logging.getLogger(__name__)


class DiscordEventDispatcher(
    Dispatcher[DiscordEvent],
    AsyncRunnable,
):
    """Routes Discord events to direct or queued execution."""

    def __init__(
        self,
        event_queue: AsyncQueue[DiscordEvent],
        queued_handler: Callable[[DiscordEvent], Awaitable[None]],
        lfg_handler: Callable[[LFG.Payload], Awaitable[None]],
        num_workers: int = 1,
    ) -> None:
        self.__event_queue = event_queue
        self.__lfg_handler = lfg_handler
        self.__worker_pool = EventWorkerPool(
            event_queue,
            queued_handler,
            str,
            num_workers,
        )

    async def dispatch(self, event: DiscordEvent) -> None:
        match event:
            case DiscordEvent(
                kind=DiscordEvent.LFG,
                payload=payload,
            ):
                assert isinstance(payload, LFG.Payload)
                logger.debug(
                    "Routing Discord event kind=%s directly",
                    event.kind,
                )
                await self.__lfg_handler(payload)
            case _:
                logger.debug(
                    "Routing Discord event kind=%s to worker queue",
                    event.kind,
                )
                await self.__event_queue.put(event)

    async def run(self) -> None:
        await self.__worker_pool.run()
