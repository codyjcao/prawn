#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteAskDelegate",)

import logging

from prawn.protocols import Replyable
from prawn_discord.sessions.AskSession import AskSession
from prawn_discord.DiscordEvent import Ask, Author
from prawn_discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler

logger = logging.getLogger(__name__)


class ConcreteAskDelegate(DiscordQueuedEventHandler.AskDelegate):
    def __init__(self, session: AskSession):
        self.__session = session

    async def ask(
        self,
        author: Author,
        request: Ask.Request,
        reply_target: Replyable,
    ) -> None:
        response = await self.__session.answer(author, request.question)
        await reply_target.reply(response)
        logger.info("Completed ask request")
