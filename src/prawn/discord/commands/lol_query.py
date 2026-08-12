#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging

import discord

from prawn.primitives import LanguageModel
from prawn.sessions import LanguageModelSession
from prawn.protocols import AsyncPuttable
from prawn.discord import DiscordEvent
from prawn.tools import MCPToolMap

logger = logging.getLogger(__name__)


async def lol_query(
    interaction: discord.Interaction,
    query: str,
    queue: AsyncPuttable[DiscordEvent]
) -> None:
    await interaction.response.defer()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.LOL(query)
    )
    await queue.put(event)


async def respond_to_lol_query_command(
    query: str,
    author_id: int,
    author: str,
    tool_map: MCPToolMap,
    session: LanguageModelSession,
) -> str:
    await session.input(
        "**Utilize the provided League of Legends tools to assist with the"
        " League of Legends-related query.**",
        role=LanguageModel.ContextItem.Role.SYSTEM
    )
    query_message = f"[{author} ({str(author_id)})] {query}"
    await session.input(query_message)
    logging.info(query_message)
    return await session.respond(tool_caller=tool_map, tools=tool_map.tools)
