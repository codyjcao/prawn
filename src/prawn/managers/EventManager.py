#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives import (
    EventHandler,
    EventSource,
    Event, 
)


class EventManager[TypedEvent: Event]:
    def __init__(
        self, 
        handler: EventHandler[TypedEvent],
        source: EventSource[TypedEvent]
    ):
        self.__handler = handler
        self.__source = source

    async def handle_event(self, event: TypedEvent) -> TypedEvent | None:
        return await self.__handler.handle(event)

    async def run_events(self) -> None:
        async for event in self.__source.events():
            response = await self.handle_event(event)
            if response is None:
                continue
            await self.__source.send_outbound_event(response)