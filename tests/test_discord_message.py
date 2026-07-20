#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.util.DiscordMessage import DiscordMessage
from tests.conftest import make_discord_message


def test_author_reads_display_name():
    raw = make_discord_message(author_name="Alice")
    message = DiscordMessage(message=raw)
    assert message.author == "Alice"


def test_content_reads_message_content():
    raw = make_discord_message(content="hello there")
    message = DiscordMessage(message=raw)
    assert message.content == "hello there"


def test_timestamp_reads_created_at():
    raw = make_discord_message()
    message = DiscordMessage(message=raw)
    assert message.timestamp == raw.created_at


def test_bot_authored_messages_are_not_filtered():
    raw = make_discord_message(
        content="bot reply", author_name="Bot", is_bot=True
    )
    message = DiscordMessage(message=raw)
    assert message.author == "Bot"
    assert message.content == "bot reply"
