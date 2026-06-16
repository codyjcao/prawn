#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass

from .language_models import LanguageModelPrimitives
from .events import EventPrimitive, EventSourcePrimitive


@dataclass(frozen=True)
class Primitives:
    language_models: LanguageModelPrimitives
    event_sources: EventSourcePrimitive
    events: EventPrimitive