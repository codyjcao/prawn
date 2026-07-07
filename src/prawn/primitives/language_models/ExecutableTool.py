#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ExecutableTool",)

from typing import Protocol, Any, runtime_checkable

from .LanguageModelPrimitives import LanguageModel


@runtime_checkable
class ExecutableTool(Protocol):
    @property
    def schema(self) -> LanguageModel.Tool: ...

    async def execute(self, args: dict[str, Any]) -> str: ...
