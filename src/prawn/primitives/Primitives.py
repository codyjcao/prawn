#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass

from .language_models import LanguageModelPrimitives
from .events import (
    EventHandler,
    EventSource,
    Event,
)


@dataclass(frozen=True)
class Primitives:
    language_models: LanguageModelPrimitives
    event_sources: EventSource
    events: Event
    event_handlers: EventHandler