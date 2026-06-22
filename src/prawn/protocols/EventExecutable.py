#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("EventExecutable",)

from typing import Protocol, runtime_checkable

from prawn.primitives import EventPrimitive


@runtime_checkable
class EventExecutable[TypedEvent: EventPrimitive](Protocol):
    async def execute(self, event: TypedEvent) -> TypedEvent: ...