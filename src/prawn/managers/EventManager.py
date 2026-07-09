#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from typing import Callable, Hashable

from prawn.primitives import (
    EventHandler,
    EventSource,
    Event,
)


class EventManager[TypedEvent: Event]:
    def __init__(
        self,
        handler: EventHandler[TypedEvent],
        source: EventSource[TypedEvent],
        partition_key: Callable[[TypedEvent], Hashable] | None = None,
    ):
        self.__handler = handler
        self.__source = source
        self.__partition_key = partition_key
        self.__queues: dict[Hashable, asyncio.Queue[TypedEvent]] = {}
        self.__workers: dict[Hashable, asyncio.Task[None]] = {}

    async def handle_event(self, event: TypedEvent) -> TypedEvent | None:
        return await self.__handler.handle(event)

    async def run_events(self) -> None:
        async for event in self.__source.events():
            response = await self.handle_event(event)
            if response is None:
                continue
            await self.__source.send_outbound_event(response)

    # Routes each event into a queue keyed by `partition_key(event)`, with
    # exactly one worker task draining each queue. Different partitions run
    # concurrently; a single partition is always strictly FIFO-serialized,
    # since it only ever has one consumer.
    async def run_events_partitioned(self) -> None:
        if self.__partition_key is None:
            raise ValueError(
                "run_events_partitioned() requires a partition_key function"
            )

        async for event in self.__source.events():
            key = self.__partition_key(event)
            if key not in self.__queues:
                queue: asyncio.Queue[TypedEvent] = asyncio.Queue()
                self.__queues[key] = queue
                self.__workers[key] = asyncio.create_task(
                    self.__run_worker(queue)
                )
            await self.__queues[key].put(event)

    async def __run_worker(self, queue: "asyncio.Queue[TypedEvent]") -> None:
        while True:
            event = await queue.get()
            try:
                response = await self.handle_event(event)
                if response is not None:
                    await self.__source.send_outbound_event(response)
            except Exception:
                # log and keep this partition's worker alive; an uncaught
                # exception here would silently kill the worker while the
                # dispatcher keeps enqueueing into an undrained queue
                pass

    async def stop(self) -> None:
        for task in self.__workers.values():
            task.cancel()
        await asyncio.gather(*self.__workers.values(), return_exceptions=True)