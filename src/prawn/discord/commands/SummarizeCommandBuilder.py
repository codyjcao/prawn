#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("SummarizeCommandBuilder", "respond_to_summarize_command")

import discord
from discord.abc import Messageable
from discord import app_commands
from discord.app_commands import CommandTree

from prawn.protocols import AsyncPuttable
from prawn.tools import FetchMessageHistoryTool
from prawn.sessions import LanguageModelSession

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.adapters import DiscordHistoricalMessageChannel

from .AbstractCommandBuilder import AbstractCommandBuilder


class SummarizeCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        event_queue: AsyncPuttable[DiscordEvent],
    ) -> None:
        @command_tree.command(
            name="summarize",
            description="Summarize recent channel activity",
        )
        @app_commands.describe(
            timeframe=(
                "How far back to look, e.g. '2 hours' or '10m' (optional)"
            )
        )
        async def summarize(
            interaction: discord.Interaction,
            timeframe: str | None = None,
        ) -> None:
            await interaction.response.defer()
            event = DiscordEvent(
                interaction=interaction,
                event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(
                    timeframe
                )
            )
            await event_queue.put(event)


async def respond_to_summarize_command(
    channel: Messageable,
    author: str,
    timeframe: str | None,
    session: LanguageModelSession,
) -> str:
    speaker = author or "`NO AUTHOR`"

    history_tool = FetchMessageHistoryTool(
        channel=DiscordHistoricalMessageChannel(channel)
    )
    timeframe = timeframe or (
        "not specified - use your judgment, default to the last "
        "hour or so"
    )

    await session.input(
        f"[{speaker}] Summarize recent activity in this channel. "
        f"Requested timeframe: {timeframe}. Call fetch_message_history "
        "with a duration/unit matching that timeframe, then summarize "
        "the messages. Keep it short."
    )
    response_text = await session.respond(
        tool_caller=lambda _name, args: history_tool.execute(args),
        tools=[history_tool],
    )

    return response_text
