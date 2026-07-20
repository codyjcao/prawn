#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Message",)

from typing import Protocol
from datetime import datetime


class Message(Protocol):
    @property
    def author(self) -> str: ...

    @property
    def content(self) -> str: ...

    @property
    def timestamp(self) -> datetime: ...