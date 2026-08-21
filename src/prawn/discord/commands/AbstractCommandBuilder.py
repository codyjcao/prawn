#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("AbstractCommandBuilder",)

from abc import ABC, abstractmethod

from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable


class AbstractCommandBuilder[Event](ABC):
    @staticmethod
    @abstractmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[Event],
    ) -> None:
        raise NotImplementedError
