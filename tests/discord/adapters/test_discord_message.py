#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.discord.adapters import DiscordMessage
from tests.conftest import make_attachment, make_discord_message


def test_author_reads_display_name():
    raw = make_discord_message(author_name="Alice")
    message = DiscordMessage(message=raw)
    assert message.author == "Alice"


def test_content_reads_message_content():
    raw = make_discord_message(content="hello there")
    message = DiscordMessage(message=raw)
    assert message.content.text == "hello there"
    assert message.content.image_urls == ()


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
    assert message.content.text == "bot reply"
    assert message.content.image_urls == ()


def test_content_notes_image_attachment_with_no_caption():
    raw = make_discord_message(
        content="", attachments=[make_attachment(filename="cat.png")]
    )
    message = DiscordMessage(message=raw)
    assert message.content.text == "(image attached: cat.png)"
    assert message.content.image_urls == (
        "https://cdn.discord.example/cat.png",
    )


def test_content_appends_image_note_after_caption_text():
    raw = make_discord_message(
        content="check this out",
        attachments=[make_attachment(filename="cat.png")],
    )
    message = DiscordMessage(message=raw)
    assert message.content.text == (
        "check this out (image attached: cat.png)"
    )
    assert message.content.image_urls == (
        "https://cdn.discord.example/cat.png",
    )


def test_content_ignores_non_image_attachments():
    raw = make_discord_message(
        content="here's the doc",
        attachments=[
            make_attachment(
                filename="report.pdf", content_type="application/pdf"
            )
        ],
    )
    message = DiscordMessage(message=raw)
    assert message.content.text == "here's the doc"
    assert message.content.image_urls == ()


def test_content_contains_urls_of_image_attachments_only():
    raw = make_discord_message(
        content="two things",
        attachments=[
            make_attachment(filename="cat.png", url="https://cdn/cat.png"),
            make_attachment(
                filename="report.pdf",
                url="https://cdn/report.pdf",
                content_type="application/pdf",
            ),
        ],
    )
    message = DiscordMessage(message=raw)
    assert message.content.image_urls == ("https://cdn/cat.png",)
