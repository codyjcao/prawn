#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteAskDelegate",)

import logging
from typing import Any, Mapping

from prawn.primitives import LanguageModel
from prawn.tools import MCPToolMap, LookupRiotIdTool
from prawn.protocols import Replyable
from prawn_discord.DiscordEvent import Ask, Author
from prawn_discord.DiscordSessionFactory import DiscordSessionFactory
from prawn_discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler

logger = logging.getLogger(__name__)


class ConcreteAskDelegate(DiscordQueuedEventHandler.AskDelegate):
    MODE_PROMPTS = {
        Ask.Request.Mode.LOL: (
            "Utilize the tools provided to assist with League of Legends "
            "queries. "
            "If the inquiry involves a member's profile, get "
            "their riot id using the `lookup_riot_id` tool. "
            "Assume everyone's account is NA unless specified otherwise"
        ),
        Ask.Request.Mode.VALORANT: (
            "Utilize the tools provided to assist with Valorant queries. "
            "Assume NA servers unless otherwise specified. "
            "If the inquiry involves a member's profile, get "
            "their riot id using the `lookup_riot_id` tool. "
            "Assume everyone's account is NA unless specified otherwise. "
        ),
    }

    def __init__(
        self,
        session_factory: DiscordSessionFactory,
        tool_maps: Mapping[Ask.Request.Mode, MCPToolMap],
        lookup_riot_id_tool: LookupRiotIdTool,
    ):
        self.__session_factory = session_factory
        self.__tool_maps = tool_maps
        self.__lookup_riot_id_tool = lookup_riot_id_tool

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
            f"[{author.display_name or 'NO AUTHOR NAME'} ({author.id})] "
            f"{request.question}"
        )

        async def tool_caller(
            name: str, args: dict[str, Any]
        ) -> LanguageModel.Tool.Result:
            if name == self.__lookup_riot_id_tool.name:
                return await self.__lookup_riot_id_tool.execute(args)
            if tool_map is not None:
                return await tool_map(name, args)
            raise ValueError(f"{name} is not an available tool")

        tools: list[LanguageModel.Tool] = [self.__lookup_riot_id_tool]
        if tool_map is not None:
            tools.extend(tool_map.tools)

        response = await session.respond(
            tool_caller=tool_caller,
            tools=tools,
        )
        await reply_target.reply(response)
        logger.info("Completed ask request mode=%s", request.mode.value)
