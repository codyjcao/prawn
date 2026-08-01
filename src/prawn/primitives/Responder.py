#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Protocol


class Responder[Event, Response](Protocol):
    async def respond(self, event: Event) -> Response | None: ...
