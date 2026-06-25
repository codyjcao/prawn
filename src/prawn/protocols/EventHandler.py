#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("EventHandler",)

from typing import Protocol, runtime_checkable

from prawn.primitives import EventPrimitive


@runtime_checkable
class EventHandler[TypedEvent: EventPrimitive](Protocol):
    async def handle(self, event: TypedEvent) -> TypedEvent | None: ...
