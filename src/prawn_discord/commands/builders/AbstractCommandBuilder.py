#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AbstractCommandBuilder",)

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

from discord.app_commands import CommandTree


class AbstractCommandBuilder[Event](ABC):
    @staticmethod
    @abstractmethod
    def build(
        command_tree: CommandTree,
        handler: Callable[[Event], Awaitable[None]],
    ) -> None:
        raise NotImplementedError
