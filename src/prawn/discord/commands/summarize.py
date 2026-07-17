#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

import discord

from prawn.discord.DiscordEvent import (
    SummarizeCommandInvocation,
    InteractionReplyPayload,
    DiscordEvent,
)
from prawn.discord.tools import FetchMessageHistoryTool
from prawn.sessions import LanguageModelSession


async def summarize(
    interaction: discord.Interaction,
    timeframe: str | None,
    queue: asyncio.Queue[DiscordEvent]
) -> None:
    # Discord bot handler registration function
    await interaction.response.defer()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(
                    timeframe=timeframe
                ),
            )
        )
    )
    await queue.put(event)

async def handle_summarize_command(
    event: DiscordEvent,
    session: LanguageModelSession,
) -> DiscordEvent:
    interaction = event._backing_item.item.interaction

    # discord.py can hand back a None channel at runtime (only
    # populated if resolvable from cache/payload) - guard before any
    # LLM/tool work.
    if interaction.channel is None:
        return DiscordEvent(
            DiscordEvent.BackingItem.INTERACTION_REPLY(
                InteractionReplyPayload(
                    interaction=interaction,
                    content=InteractionReplyPayload.Content(
                        text=(
                            "Couldn't find this channel's history to "
                            "summarize."
                        )
                    ),
                )
            )
        )

    data = event.data
    speaker = data.author_name or data.author_id or "`NO AUTHOR`"
    match data.content:
        case DiscordEvent.Data.Content(
            case=DiscordEvent.Data.Content.SUMMARIZE,
            item=SummarizeCommandInvocation.Content(timeframe=timeframe),
        ):
            pass
        case _:
            raise ValueError(
                f"Content is of wrong type: {data.content.case.name}"
            )

    # Constructed per-invocation, not a shared singleton, since each
    # invocation has a different channel.
    history_tool = FetchMessageHistoryTool(channel=interaction.channel)
    timeframe = timeframe or (
        "not specified - use your judgment, default to the last "
        "hour or so"
    )

    await session.input(
        f"[{speaker}] Summarize recent activity in this channel. "
        f"Requested timeframe: {timeframe}. Call fetch_message_history "
        "with a duration/unit matching that timeframe, then summarize "
        "the messages: main topics, decisions, and any open "
        "questions. Keep it short."
    )
    response_text = await session.respond(tools=[history_tool])

    return DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(
                interaction=interaction,
                content=InteractionReplyPayload.Content(text=response_text),
            )
        )
    )