#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AbstractAgenticWorkflow",)

from abc import ABC, abstractmethod


class AbstractAgenticWorkflow[Input, Output](ABC):
    @abstractmethod
    async def respond(self, input: Input) -> Output:
        raise NotImplementedError
