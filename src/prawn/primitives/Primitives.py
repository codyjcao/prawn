#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass

from .language_models import LanguageModelPrimitives


@dataclass(frozen=True)
class Primitives:
    language_models: LanguageModelPrimitives