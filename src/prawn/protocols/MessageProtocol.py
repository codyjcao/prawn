#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("MessageProtocol",)

from datetime import datetime
from typing import Protocol


class MessageProtocol[ContentType](Protocol):
    @property
    def author(self) -> str: ...

    @property
    def content(self) -> ContentType: ...

    @property
    def timestamp(self) -> datetime: ...
