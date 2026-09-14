#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("EventWorkerPool",)

import asyncio
import logging
from collections.abc import Awaitable, Callable

from prawn.protocols import AsyncGettable, AsyncRunnable

logger = logging.getLogger(__name__)


class EventWorkerPool[Event](AsyncRunnable):
    def __init__(
        self,
        event_queue: AsyncGettable[Event],
        event_handler: Callable[[Event], Awaitable[None]],
        event_string: Callable[[Event], str],
        num_workers: int = 1,
    ):
        if num_workers < 1:
            raise ValueError("Number of workers needs to be at least 1")
        self.__num_workers = num_workers
        self.__event_queue = event_queue
        self.__event_handler = event_handler
        self.__event_string = event_string
        self.__workers: set[asyncio.Task[None]] = set()

    async def run(self) -> None:
        if self.__workers:
            raise RuntimeError("Event worker pool is already running")

        workers = {
            asyncio.create_task(
                self.__run_worker(),
                name=f"event-worker-{worker_number}",
            )
            for worker_number in range(self.__num_workers)
        }
        self.__workers = workers
        logger.info(
            "Started event worker pool workers=%d",
            self.__num_workers,
        )

        try:
            await asyncio.gather(*workers)
        finally:
            logger.info("Stopping event worker pool")
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            self.__workers.clear()
            logger.info("Event worker pool stopped")

    async def __run_worker(self) -> None:
        while True:
            event = await self.__event_queue.get()
            try:
                await self.__event_handler(event)
            except Exception:
                logger.exception(
                    "Error handling event: %s",
                    self.__describe_event(event),
                )

    def __describe_event(self, event: Event) -> str:
        try:
            return self.__event_string(event)
        except Exception:
            logger.exception("Error formatting event for logging")
            return f"<{type(event).__name__}>"
