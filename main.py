#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import logging
import os
from contextlib import AsyncExitStack

import discord
import psycopg
from dotenv import load_dotenv

from prawn_discord import (
    DiscordEvent,
    DiscordEventDispatcher,
    DiscordEventRegistrar,
    DiscordQueuedEventHandler,
    PrawnClient,
)
from prawn_discord.sessions import (
    AskSession,
    DiscordSessionFactory,
    FactCheckSession,
)
from prawn_discord.adapters import (
    ChannelBackedSendable,
    DiscordScheduledEventCreator,
    InteractionBackedReplyable,
    MessageableChannelFetcher,
)
from prawn_discord.commands.lfg import LFGService
from prawn_discord.delegates import (
    ConcreteAskDelegate,
    ConcreteFactCheckDelegate,
    ConcreteRemindDelegate,
    ConcreteScheduleEventDelegate,
    ConcreteSummarizeDelegate,
)
from prawn.primitives import (
    ConcreteLanguageModelPrimitives,
    LanguageModelType,
)
from prawn.repositories import PostgresRiotIdRepository
from prawn.tools import (
    LookupRiotIdTool,
    create_league_tool_map,
    create_opgg_client,
    create_valorant_tool_map,
)
from prawn.util import InMemoryAsyncEventTimer

logger = logging.getLogger(__name__)


async def main() -> None:
    load_dotenv()
    discord.utils.setup_logging(
        level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper()),
        root=True,
    )

    bot_token = os.environ["DISCORD_BOT_TOKEN"]
    openai_api_key = os.environ.get("OPENAI_API_KEY")
    openrouter_api_key = os.environ.get("OPENROUTER_API_KEY")

    language_model_type = LanguageModelType.GEMMA_4_26B_A4B

    guild_id = int(os.environ["DISCORD_GUILD_ID"])
    num_workers = int(os.environ.get("DISCORD_EVENT_WORKERS", "4"))
    logger.info(
        "Configuring Prawn guild_id=%d event_workers=%d",
        guild_id,
        num_workers,
    )

    language_model = ConcreteLanguageModelPrimitives(
        openai_api_key=openai_api_key,
        openrouter_api_key=openrouter_api_key,
    ).make_language_model(language_model_type)
    session_factory = DiscordSessionFactory(language_model)

    client = PrawnClient(
        intents=discord.Intents.default(),
        token=bot_token,
        guild_id=guild_id,
    )
    channel_fetcher = MessageableChannelFetcher(client.bot)
    event_queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()

    dispatcher: DiscordEventDispatcher

    async def dispatch_reminder(event: DiscordEvent) -> None:
        await dispatcher.dispatch(event)

    reminder_timer = InMemoryAsyncEventTimer(dispatch_reminder)
    lfg_service = LFGService(channel_fetcher)
    opgg_client = create_opgg_client()

    logger.info("Connecting OPGG MCP client...")
    async with AsyncExitStack() as stack:
        database_connection = psycopg.connect(os.environ["SUPABASE_URL"])
        stack.callback(database_connection.close)
        lookup_riot_id_tool = LookupRiotIdTool(
            PostgresRiotIdRepository(database_connection)
        )
        await stack.enter_async_context(opgg_client)
        logger.info("Loading OPGG tool maps...")
        league_tool_map = await create_league_tool_map(opgg_client)
        valorant_tool_map = await create_valorant_tool_map(opgg_client)
        logger.info(
            "Loaded OPGG tool maps league_tools=%d valorant_tools=%d",
            len(league_tool_map.tools),
            len(valorant_tool_map.tools),
        )

        ask_session = AskSession(
            session_factory,
            league_tool_map,
            valorant_tool_map,
            lookup_riot_id_tool,
        )
        fact_check_session = FactCheckSession(
            session_factory,
            league_tool_map,
            valorant_tool_map,
            lookup_riot_id_tool,
            channel_fetcher,
        )
        queued_handler = DiscordQueuedEventHandler(
            ConcreteSummarizeDelegate(session_factory, channel_fetcher),
            ConcreteAskDelegate(ask_session),
            ConcreteRemindDelegate(session_factory, reminder_timer),
            ConcreteScheduleEventDelegate(session_factory),
            DiscordScheduledEventCreator(guild_id, client.bot),
            lambda interaction: InteractionBackedReplyable(
                interaction,
                channel_fetcher,
            ),
            lambda channel_id: ChannelBackedSendable(
                channel_id,
                channel_fetcher,
            ),
            fact_check_delegate=ConcreteFactCheckDelegate(
                fact_check_session
            ),
        )
        dispatcher = DiscordEventDispatcher(
            event_queue,
            queued_handler.handle,
            lfg_service,
            num_workers,
        )
        DiscordEventRegistrar(client.bot, dispatcher.dispatch)

        async with client:
            await dispatcher.run()


if __name__ == "__main__":
    asyncio.run(main())
