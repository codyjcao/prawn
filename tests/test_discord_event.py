#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.discord.DiscordEvent import (
    AskCommandInvocation,
    DiscordEvent,
    InteractionReplyPayload,
    SummarizeCommandInvocation,
)
from tests.conftest import make_discord_interaction


def test_summarize_command_type():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(
                    timeframe="a couple hours"
                ),
            )
        )
    )
    assert event.type == "SUMMARIZE_COMMAND"


def test_summarize_command_data():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(
                    timeframe="a couple hours"
                ),
            )
        )
    )
    data = event.data
    assert data.content.kind is DiscordEvent.Data.Content.SUMMARIZE
    assert data.content.item.timeframe == "a couple hours"
    assert data.author_id == 222
    assert data.author_name == "Codes"
    assert data.guild_id == 333


def test_summarize_command_no_timeframe():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(timeframe=None),
            )
        )
    )
    assert event.data.content.kind is DiscordEvent.Data.Content.SUMMARIZE
    assert event.data.content.item.timeframe is None


def test_summarize_command_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(timeframe=None),
            )
        )
    )
    assert event.channel_id == 111


def test_ask_command_type():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(
                    question="what do you think?"
                ),
            )
        )
    )
    assert event.type == "ASK_COMMAND"


def test_ask_command_data():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(
                    question="what do you think?"
                ),
            )
        )
    )
    data = event.data
    assert data.content.kind is DiscordEvent.Data.Content.ASK
    assert data.content.item.question == "what do you think?"
    assert data.author_id == 222
    assert data.author_name == "Codes"
    assert data.guild_id == 333


def test_ask_command_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(
                    question="what do you think?"
                ),
            )
        )
    )
    assert event.channel_id == 111


def test_interaction_reply_type():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(
                interaction=interaction,
                content=InteractionReplyPayload.Content(text="hello"),
            )
        )
    )
    assert event.type == "INTERACTION_REPLY"


def test_interaction_reply_data():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(
                interaction=interaction,
                content=InteractionReplyPayload.Content(text="hello"),
            )
        )
    )
    data = event.data
    assert data.content.kind is DiscordEvent.Data.Content.REPLY
    assert data.content.item.text == "hello"


def test_interaction_reply_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(
                interaction=interaction,
                content=InteractionReplyPayload.Content(text="hello"),
            )
        )
    )
    assert event.channel_id == 111
