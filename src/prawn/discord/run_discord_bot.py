#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("run_discord_bot",)

import asyncio
import logging

import discord

from prawn.primitives import LanguageModel
from prawn.managers import EventManager
from prawn.tools.mcp import (
    create_league_tool_map, 
    create_opgg_client,
    create_valorant_tool_map,
)

from .DiscordClient import DiscordClient
from .DiscordEvent import DiscordEvent
from .DiscordEventResponder import DiscordEventResponder
from .DiscordEventSource import DiscordEventSource
from .DiscordResponse import DiscordResponse
from .DiscordResponseSink import DiscordResponseSink

logger = logging.getLogger(__name__)


async def run_discord_bot(
    language_model: LanguageModel,
    bot_token: str,
    event_queue: asyncio.Queue[DiscordEvent] | None = None,
    name: str = "Prawn",
    guild_id: int | None = None,
    intents: discord.Intents | None = None,
) -> None:
    event_queue = event_queue or asyncio.Queue()
    intents = intents or discord.Intents.default()
    opgg_client = create_opgg_client()

    logger.info("Connecting Discord client...")
    async with DiscordClient(
        bot_token=bot_token, intents=intents, name=name, guild_id=guild_id
    ) as discord_client:
        logger.info("Discord client ready. Connecting OPGG MCP client...")
        async with opgg_client as mcp_client:
            logger.info("OPGG MCP client ready. Fetching LoL tool map...")
            lol_tool_map = await create_league_tool_map(mcp_client)
            logger.info("LoL tool map ready: %s", [
                tool.name for tool in lol_tool_map.tools
            ])

            logger.info("Fetching Valorant tool map...")
            valorant_tool_map = await create_valorant_tool_map(mcp_client)
            logger.info("Valorant tool map ready: %s", [
                tool.name for tool in valorant_tool_map.tools
            ])

            responder = DiscordEventResponder(
                language_model,
                lol_tool_map,
                valorant_tool_map,
                discord_client.bot,
            )
            source = DiscordEventSource(discord_client.bot, event_queue)
            sink = DiscordResponseSink(discord_client.bot, event_queue)

            logger.info("Syncing command tree...")
            await discord_client.sync()
            logger.info("Command tree synced.")
            
            event_manager = EventManager[DiscordEvent, DiscordResponse](
                responder=responder,
                source=source,
                sink=sink,
                partition_key=lambda event: event.channel_id,
            )

            try:
                await event_manager.run_events()
            except Exception as e:
                raise e
            finally:
                await event_manager.stop()
