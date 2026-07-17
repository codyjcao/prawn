#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

import discord

from prawn.sessions import LanguageModelSession
from prawn.discord.DiscordEvent import (
    DiscordEvent, 
    AskCommandInvocation,
    InteractionReplyPayload,
)
from prawn.discord.tools import FetchMessageHistoryTool


async def ask(
    interaction: discord.Interaction,
    question: str,
    queue: asyncio.Queue[DiscordEvent]
) -> None:
    # For Discord bot registration
    await interaction.response.defer()
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(question=question),
            )
        )
    )
    await queue.put(event)


async def handle_ask_command(
    event: DiscordEvent,
    session: LanguageModelSession,
) -> DiscordEvent:
    interaction = event._backing_item.item.interaction

    if interaction.channel is None:
        return DiscordEvent(
            DiscordEvent.BackingItem.INTERACTION_REPLY(
                InteractionReplyPayload(
                    interaction=interaction,
                    content=InteractionReplyPayload.Content(
                        text=(
                            "Couldn't find this channel's history to "
                            "answer that."
                        )
                    ),
                )
            )
        )

    data = event.data
    speaker = data.author_name or data.author_id or "`NO AUTHOR`"
    match data.content:
        case DiscordEvent.Data.Content(
            case=DiscordEvent.Data.Content.ASK,
            item=AskCommandInvocation.Content(question=question),
        ):
            pass
        case _:
            raise ValueError(
                f"Content is of wrong type: {data.content.case.name}"
            )

    history_tool = FetchMessageHistoryTool(channel=interaction.channel)

    await session.input(
        f"[{speaker}] {question}\n\n"
        "If this references something discussed earlier in the "
        "channel, call fetch_message_history for relevant recent "
        "context before answering."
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