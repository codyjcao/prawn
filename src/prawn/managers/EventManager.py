#!/usr/bin/env python
# -*- coding: utf-8 -*-

from asyncio import create_task

from prawn.primitives import EventPrimitive, EventSourcePrimitive
from prawn.protocols import EventExecutable


class EventManager[TypedEvent: EventPrimitive]:
    def __init__(
        self, 
        executor: EventExecutable[TypedEvent],
        source: EventSourcePrimitive[TypedEvent]
    ):
        self.__executor = executor
        self.__event_history: list[TypedEvent] = []
        self.__source = source
    
    async def execute_event(self, event: TypedEvent) -> TypedEvent:
        return await self.__executor.execute(event)

    async def stream_events(self) -> None:
        async for event in self.__source.events():
            response = await self.execute_event(event)
            await self.__source.send_outbound_event(response)
            self.__event_history += [event, response]

    @property
    def history(self) -> list[TypedEvent]:
        return self.__event_history




    