#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Message",)

from typing import Protocol
from datetime import datetime


class Message[MessageContent](Protocol):
    @property
    def author(self) -> str: ...

    @property
    def content(self) -> MessageContent: ...

    @property
    def image_urls(self) -> tuple[str, ...]: ...

    @property
    def timestamp(self) -> datetime: ...