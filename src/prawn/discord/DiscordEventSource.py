#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventSource",)

from typing import AsyncIterable, AsyncIterator
import logging

import discord
from discord.ext import commands
from discord import app_commands

from prawn.protocols import AsyncQueue

from .commands import (
    summarize as _summarize,
    schedule as _schedule,
    ask as _ask,
    remind as _remind,
    lfg as _lfg,
    lol_query as _lol_query,
    valorant_query as _valorant_query,
)
from .DiscordEvent import (
    DiscordEvent, LFGReactionPayload,
)

logger = logging.getLogger(__name__)


class DiscordEventSource(AsyncIterable[DiscordEvent]):
    def __init__(
        self,
        bot: commands.Bot,
        event_queue: AsyncQueue[DiscordEvent]
    ):
        self.__bot = bot
        self.__event_queue = event_queue
        self._register_handlers()

    async def __aiter__(self) -> AsyncIterator[DiscordEvent]:
        while True:
            yield await self.__event_queue.get()

    def _register_handlers(self) -> None:
        @self.__bot.tree.command(
            name="summarize", description="Summarize recent channel activity"
        )
        @app_commands.describe(
            timeframe=(
                "How far back to look, e.g. '2 hours' or '10m' (optional)"
            )
        )
        async def summarize(
            interaction: discord.Interaction, timeframe: str | None = None
        ) -> None:
            await _summarize(interaction, timeframe, self.__event_queue)

        @self.__bot.tree.command(
                name="ask", description="Ask the bot something"
            )
        @app_commands.describe(question="What to ask")
        async def ask(
            interaction: discord.Interaction, question: str
        ) -> None:
            await _ask(interaction, question, self.__event_queue)

        @self.__bot.tree.command(
            name="schedule", description="Schedule an event"
        )
        @app_commands.describe(
            what="What the event is, e.g. 'movie night'",
            when=(
                "When it should happen, e.g. 'next friday at 8pm' or "
                "'in 2 hours'"
            ),
            channel=(
                "Which voice/stage channel to host it in (omit if using "
                "`location`)"
            ),
            location=(
                "Somewhere else it's happening, e.g. 'Alice's place' "
                "(omit if using `channel`)"
            ),
            description="Optional extra details for the event (optional)",
        )
        async def schedule(
            interaction: discord.Interaction,
            what: str,
            when: str,
            channel: discord.VoiceChannel | discord.StageChannel | None = None,
            location: str | None = None,
            description: str | None = None,
        ) -> None:
            await _schedule(
                interaction, what, when, channel, location, description,
                self.__event_queue
            )

        @self.__bot.tree.command(
            name="remind", description="Set a reminder"
        )
        @app_commands.describe(
            message="What to be reminded about",
            timer=(
                "How long from now, e.g. 'in 10 minutes' (omit if using "
                "`time`; defaults to 10 minutes if both are omitted)"
            ),
            time=(
                "When it should happen, e.g. 'tomorrow at noon' (omit if "
                "using `timer`)"
            ),
        )
        async def remind(
            interaction: discord.Interaction,
            message: str,
            timer: str | None = None,
            time: str | None = None,
        ) -> None:
            await _remind(interaction, message, timer, time, self.__event_queue)

        @self.__bot.tree.command(
            name="lfg", description="Look for a group to play a game"
        )
        @app_commands.describe(
            game="What game, e.g. 'Valorant'",
            players="How many people are needed (including you)",
            note="Optional extra details (optional)",
            wait_minutes=(
                "How long to wait for the party to fill, in minutes "
                "(optional, defaults to 30, capped at 90)"
            ),
        )
        async def lfg(
            interaction: discord.Interaction,
            game: str,
            players: int,
            note: str | None = None,
            wait_minutes: int | None = None,
        ) -> None:
            await _lfg(
                interaction, game, players, note, wait_minutes, self.__event_queue
            )

        @self.__bot.tree.command(
            name="lol",
            description=(
                "Ask a general League of Legends question (builds, "
                "matchups, etc.)"
            ),
        )
        @app_commands.describe(
            query="What to ask, e.g. 'best build for Ezreal into Zed'"
        )
        async def lol(
            interaction: discord.Interaction, query: str
        ) -> None:
            await _lol_query(interaction, query, self.__event_queue)

        @self.__bot.tree.command(
            name="valorant",
            description=(
                "Ask a general Valorant question (agents, maps, "
                "compositions, etc.)"
            ),
        )
        @app_commands.describe(
            query="What to ask, e.g. 'best agent comp for Bind'"
        )
        async def valorant(
            interaction: discord.Interaction, query: str
        ) -> None:
            await _valorant_query(interaction, query, self.__event_queue)

        @self.__bot.event
        async def on_raw_reaction_add(
            payload: discord.RawReactionActionEvent
        ) -> None:
            # probably should filter by payload.message_id first
            # and check which event it belongs to
            if payload.emoji.name != "👍":
                return
            if payload.member is None or payload.member.bot:
                return
            event = DiscordEvent(
                channel_id=payload.channel_id,
                event_type=DiscordEvent.EventType.LFG_REACTION(
                    LFGReactionPayload(payload.message_id, payload.user_id)
                ),
            )
            await self.__event_queue.put(event)

    