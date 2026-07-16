#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    DiscordOutboundPayload,
    InteractionReplyPayload,
    ResearchCommandInvocation,
    SummarizeCommandInvocation,
)
from tests.conftest import make_discord_interaction, make_discord_message


def test_message_create_type():
    event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message())
    )
    assert event.type == "MESSAGE_CREATE"


def test_message_create_data():
    msg = make_discord_message(content="!ping")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(msg))
    data = event.data
    content = data.content
    assert content.kind is DiscordEvent.Data.Content.TEXT
    assert content.item == "!ping"
    assert data.author_id == 222
    assert data.author_name == "Codes"
    assert data.guild_id == 333
    assert data.attachment_urls == []


def test_message_create_channel_id():
    msg = make_discord_message(content="!ping")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(msg))
    assert event.channel_id == 111


def test_message_create_no_guild():
    msg = make_discord_message(guild_id=None)
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(msg))
    assert event.data.guild_id is None


def test_message_send_type():
    payload = DiscordOutboundPayload(channel_id=111, text="hello")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_SEND(payload))
    assert event.type == "MESSAGE_SEND"


def test_message_send_data():
    payload = DiscordOutboundPayload(channel_id=111, text="hello")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_SEND(payload))
    data = event.data
    assert data.content.kind is DiscordEvent.Data.Content.TEXT
    assert data.content.item == "hello"
    assert data.author_id is None
    assert data.author_name is None
    assert data.attachment_urls == []


def test_message_send_channel_id():
    payload = DiscordOutboundPayload(channel_id=111, text="hello")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_SEND(payload))
    assert event.channel_id == 111


def test_research_command_type():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.RESEARCH_COMMAND(
            ResearchCommandInvocation(interaction=interaction, query="shrimp")
        )
    )
    assert event.type == "RESEARCH_COMMAND"


def test_research_command_data():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.RESEARCH_COMMAND(
            ResearchCommandInvocation(interaction=interaction, query="shrimp")
        )
    )
    data = event.data
    content = data.content
    assert content.kind is DiscordEvent.Data.Content.QUERY
    assert content.item == "shrimp"
    assert data.author_id == 222
    assert data.author_name == "Codes"
    assert data.guild_id == 333


def test_research_command_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.RESEARCH_COMMAND(
            ResearchCommandInvocation(interaction=interaction, query="shrimp")
        )
    )
    assert event.channel_id == 111


def test_summarize_command_type():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction, timeframe="a couple hours"
            )
        )
    )
    assert event.type == "SUMMARIZE_COMMAND"


def test_summarize_command_data():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction, timeframe="a couple hours"
            )
        )
    )
    data = event.data
    assert data.content.kind is DiscordEvent.Data.Content.TIMEFRAME
    assert data.content.item == "a couple hours"
    assert data.author_id == 222
    assert data.author_name == "Codes"
    assert data.guild_id == 333


def test_summarize_command_no_timeframe():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(interaction=interaction, timeframe=None)
        )
    )
    assert event.data.content.kind is DiscordEvent.Data.Content.TIMEFRAME
    assert event.data.content.item is None


def test_summarize_command_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(interaction=interaction, timeframe=None)
        )
    )
    assert event.channel_id == 111


def test_interaction_reply_type():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(interaction=interaction, text="hello")
        )
    )
    assert event.type == "INTERACTION_REPLY"


def test_interaction_reply_data():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(interaction=interaction, text="hello")
        )
    )
    data = event.data
    assert data.content.kind is DiscordEvent.Data.Content.TEXT
    assert data.content.item == "hello"


def test_interaction_reply_channel_id():
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(interaction=interaction, text="hello")
        )
    )
    assert event.channel_id == 111
