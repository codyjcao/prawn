#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("EventManager",)

from typing import Callable, Hashable, AsyncIterable
import asyncio
import logging

from prawn.protocols import AsyncPuttable
from prawn.primitives import Responder, ScheduledEvent

logger = logging.getLogger(__name__)


class EventManager[Event, Response]:
    def __init__(
        self,
        responder: Responder[Event, Response],
        source: AsyncIterable[Event],
        sink: AsyncPuttable[Response],
        partition_key: Callable[[Event], Hashable],
    ):
        self.__responder = responder
        self.__source = source
        self.__sink = sink
        self.__partition_key = partition_key
        self.__queues: dict[Hashable, asyncio.Queue[Event]] = {}
        self.__workers: dict[Hashable, asyncio.Task[None]] = {}
        self.__scheduled_tasks: dict[Hashable, asyncio.Task[None]] = {}

    async def run_events(self) -> None:
        async for event in self.__source:
            await self.__enqueue(event)

    async def __enqueue(self, event: Event) -> None:
        key = self.__partition_key(event)
        if key not in self.__queues:
            queue: asyncio.Queue[Event] = asyncio.Queue()
            self.__queues[key] = queue
            self.__workers[key] = asyncio.create_task(
                self.__run_worker(key, queue)
            )
        await self.__queues[key].put(event)

    async def __run_worker(
        self, key: Hashable, queue: "asyncio.Queue[Event]"
    ) -> None:
        while True:
            event = await queue.get()
            try:
                result = await self.__responder.respond(event)
                if result.response is not None:
                    await self.__sink.put(result.response)
                for cancel_key in result.cancel:
                    self.__cancel_scheduled(cancel_key)
                for scheduled in result.schedule:
                    self.__schedule(scheduled)
            except Exception:
                # log and keep this partition's worker alive; an uncaught
                # exception here would silently kill the worker while the
                # dispatcher keeps enqueueing into an undrained queue
                logger.exception(
                    "Unhandled exception processing event %r in "
                    "partition %r",
                    event, key,
                )

    def __schedule(self, scheduled: ScheduledEvent[Event]) -> None:
        async def _deliver() -> None:
            await asyncio.sleep(max(scheduled.delay.total_seconds(), 0))
            self.__scheduled_tasks.pop(scheduled.key, None)
            await self.__enqueue(scheduled.event)

        task = asyncio.create_task(_deliver())

        if self.__scheduled_tasks.get(scheduled.key) is not None:
            # log overwrite
            self.__cancel_scheduled(scheduled.key)
        
        self.__scheduled_tasks[scheduled.key] = task

    def __cancel_scheduled(self, key: Hashable) -> None:
        task = self.__scheduled_tasks.pop(key, None)
        if task is not None:
            task.cancel()

    async def stop(self) -> None:
        for task in self.__scheduled_tasks.values():
            task.cancel()
        for task in self.__workers.values():
            task.cancel()
        await asyncio.gather(
            *self.__scheduled_tasks.values(),
            *self.__workers.values(),
            return_exceptions=True,
        )