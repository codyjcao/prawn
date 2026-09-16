#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone

from prawn.discord.adapters import (
    ChannelBackedHistoryFetchable,
    DiscordMessage,
)
from tests.conftest import make_discord_channel, make_discord_message


async def test_history_wraps_raw_messages_as_message_protocol():
    raw_messages = [
        make_discord_message(content="first", author_name="Alice"),
        make_discord_message(content="second", author_name="Bob"),
    ]
    backing_channel = make_discord_channel(raw_messages)
    channel = ChannelBackedHistoryFetchable(backing_channel)

    messages = [m async for m in channel.fetch_history(limit=10)]

    assert [(m.author, m.content) for m in messages] == [
        ("Alice", DiscordMessage.Content("[Alice (111)]first")),
        ("Bob", DiscordMessage.Content("[Bob (111)]second")),
    ]


async def test_history_forwards_args_to_backing_channel():
    backing_channel = make_discord_channel([])
    channel = ChannelBackedHistoryFetchable(backing_channel)
    after = datetime(2026, 1, 1, tzinfo=timezone.utc)
    before = datetime(2026, 1, 2, tzinfo=timezone.utc)

    __ = [_ async for _ in channel.fetch_history(
        limit=5, after=after, before=before, oldest_first=False
    )]

    backing_channel.history.assert_called_once_with(
        limit=5, before=before, after=after, oldest_first=False
    )
