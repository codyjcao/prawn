#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Connectable",)

from typing import Protocol, Self, runtime_checkable


@runtime_checkable
class Connectable(Protocol):
    async def connect(self) -> None: ...

    async def close(self) -> None: ...

    async def __aenter__(self) -> Self: ...

    async def __aexit__(self, exc_type, exc, tb) -> None: ...
