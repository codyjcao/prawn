#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteAskDelegate",)

from typing import Protocol
from collections.abc import Mapping

from prawn.primitives import LanguageModel
from prawn.tools import MCPToolMap
from prawn.protocols import Replyable
from prawn.sessions import LanguageModelSession
from prawn.discord.PrawnEvent import Ask
from prawn.discord.PrawnEventDispatcher import PrawnEventDispatcher


class ConcreteAskDelegate(PrawnEventDispatcher.AskDelegate):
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
        session: LanguageModelSession,
        tool_maps: Mapping[Ask.Request.Mode, MCPToolMap],
    ):
        self.__session = session
        self.__tool_maps = tool_maps

    async def ask(
        self,
        request: Ask.Request,
        reply_target: Replyable,
    ) -> None:
        prompt = self.MODE_PROMPTS.get(request.mode)
        if prompt is not None:
            await self.__session.input(
                prompt,
                role=LanguageModel.ContextItem.Role.SYSTEM,
            )

        await self.__session.input(request.question)

        tool_map = self.__tool_maps.get(request.mode)
        response = await self.__session.respond(
            tool_caller=tool_map,
            tools=tool_map.tools if tool_map is not None else None,
        )
        await reply_target.reply(response)
