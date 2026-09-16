#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteAskDelegate",)

import logging
from typing import Mapping

from prawn.primitives import LanguageModel
from prawn.tools import MCPToolMap
from prawn.protocols import Replyable
from prawn.discord.DiscordEvent import Ask, Author
from prawn.discord.DiscordSessionFactory import DiscordSessionFactory
from prawn.discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler

logger = logging.getLogger(__name__)


class ConcreteAskDelegate(DiscordQueuedEventHandler.AskDelegate):
    MODE_PROMPTS = {
        Ask.Request.Mode.LOL: (
            "Utilize the tools provided to assist with League of Legends "
            "queries."
        ),
        Ask.Request.Mode.VALORANT: (
            "Utilize the tools provided to assist with Valorant queries."
        ),
    }

    def __init__(
        self,
        session_factory: DiscordSessionFactory,
        tool_maps: Mapping[Ask.Request.Mode, MCPToolMap],
    ):
        self.__session_factory = session_factory
        self.__tool_maps = tool_maps

    async def ask(
        self,
        author: Author,
        request: Ask.Request,
        reply_target: Replyable,
    ) -> None:
        tool_map = self.__tool_maps.get(request.mode)
        logger.info(
            "Handling ask request mode=%s tools_enabled=%s",
            request.mode.value,
            tool_map is not None,
        )
        session = self.__session_factory()
        prompt = self.MODE_PROMPTS.get(request.mode)
        if prompt is not None:
            await session.input(
                prompt,
                role=LanguageModel.ContextItem.Role.SYSTEM,
            )

        await session.input(
            f"[{author.display_name or 'NO AUTHOR'} ({author.id})] "
            f"{request.question}"
        )

        response = await session.respond(
            tool_caller=tool_map,
            tools=tool_map.tools if tool_map is not None else None,
        )
        await reply_target.reply(response)
        logger.info("Completed ask request mode=%s", request.mode.value)
