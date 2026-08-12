#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("run_discord_bot",)

import asyncio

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

    async with DiscordClient(
        bot_token=bot_token, intents=intents, name=name, guild_id=guild_id
    ) as discord_client, opgg_client as mcp_client:
        lol_tool_map = await create_league_tool_map(mcp_client)
        bot = discord_client.bot
        responder = DiscordEventResponder(
            language_model,
            lol_tool_map, 
            bot,
        )
        source = DiscordEventSource(bot, event_queue)
        sink = DiscordResponseSink(bot, event_queue)

        event_manager = EventManager[DiscordEvent, DiscordResponse](
            responder=responder,
            source=source,
            sink=sink,
            partition_key=lambda event: event.channel_id,
        )

        await event_manager.run_events()
