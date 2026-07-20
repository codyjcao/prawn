#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone

from prawn.util.DiscordHistoricalChannel import DiscordHistoricalChannel
from tests.conftest import make_discord_channel, make_discord_message


async def test_history_wraps_raw_messages_as_message_protocol():
    raw_messages = [
        make_discord_message(content="first", author_name="Alice"),
        make_discord_message(content="second", author_name="Bob"),
    ]
    backing_channel = make_discord_channel(raw_messages)
    channel = DiscordHistoricalChannel(backing_channel)

    messages = [m async for m in channel.history(limit=10)]

    assert [(m.author, m.content) for m in messages] == [
        ("Alice", "first"),
        ("Bob", "second"),
    ]


async def test_history_forwards_args_to_backing_channel():
    backing_channel = make_discord_channel([])
    channel = DiscordHistoricalChannel(backing_channel)
    after = datetime(2026, 1, 1, tzinfo=timezone.utc)
    before = datetime(2026, 1, 2, tzinfo=timezone.utc)

    __ = [_ async for _ in channel.history(
        limit=5, after=after, before=before, oldest_first=False
    )]

    backing_channel.history.assert_called_once_with(
        limit=5, before=before, after=after, oldest_first=False
    )
