#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteRemindDelegate",)

from typing import Protocol
from datetime import datetime

from discord.abc import Messageable

from prawn.sessions import LanguageModelSession
from prawn.discord.PrawnEvent import Remind
from prawn.discord.PrawnEventDispatcher import PrawnEventDispatcher
from prawn.protocols import Fetcher, Replyable, Sendable


class ConcreteRemindDelegate(PrawnEventDispatcher.RemindDelegate):
    def __init__(
        self,
        session: LanguageModelSession,
        channel_fetcher: Fetcher[Messageable, int],
    ):
        self.__session = session
        self.__channel_fetcher = channel_fetcher

    async def schedule_reminder(
        self,
        channel_id: int,
        creator_id: int,
        request: Remind.Request,
        reply_target: Replyable
    ) -> None:
        ...

    async def deliver_reminder(
        self, 
        message: str, 
        channel: Sendable, 
        creator_id: int
    ) -> None:
        await channel.send(message)