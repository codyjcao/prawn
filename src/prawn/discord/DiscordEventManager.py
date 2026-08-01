#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventManager",)

import discord

from prawn.primitives import LanguageModel
from prawn.discord import DiscordEvent, DiscordResponse
from prawn.managers import EventManager

from .DiscordEventResponder import DiscordEventResponder
from .DiscordClient import DiscordClient


class DiscordEventManager:
    def __init__(
        self,
        language_model: LanguageModel,
        bot_token: str,
        name: str = "PrawnAI",
        guild_id: int | None = None,
        intents: discord.Intents | None = None
    ) -> None:
        self.__language_model = language_model
        intents = intents or discord.Intents.default()
        self.__client = DiscordClient(
            bot_token=bot_token,
            intents=intents,
            name=name,
            guild_id=guild_id
        )

    async def run_events(self):
        async with self.__client as client:
            event_handler = DiscordEventResponder(
                self.__language_model, client.bot
            )

            event_manager = EventManager[DiscordEvent, DiscordResponse](
                responder=event_handler,
                source=client,
                sink=client,
                partition_key=lambda event: event.channel_id
            )

            await event_manager.run_events_partitioned()