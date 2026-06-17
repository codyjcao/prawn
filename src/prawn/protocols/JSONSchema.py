#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("JSONSchema",)

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class JSONSchema[T](Protocol):
    def json_schema(self) -> dict[str, Any]: ...

    def validate_against_schema(self, data: Any) -> T: ...

    def serialize_to_json(self, obj: T) -> dict[str, Any]: ...
