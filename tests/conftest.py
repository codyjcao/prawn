#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.abc import Messageable

from prawn.primitives import LanguageModel


@dataclass
class MockContextItem:
    # Pyright requires nested types to be present as class members to satisfy
    # a Protocol that defines them as nested classes.
    Role = LanguageModel.ContextItem.Role
    Content = LanguageModel.ContextItem.Content

    role: LanguageModel.ContextItem.Role
    content: LanguageModel.ContextItem.Content


class StubLanguageModel:
    def make_context_item(
        self,
        role: LanguageModel.ContextItem.Role,
        content: LanguageModel.ContextItem.Content,
    ) -> MockContextItem:
        return MockContextItem(role=role, content=content)

    async def invoke(
        self,
        context: LanguageModel.Context,
        last_response_token: LanguageModel.ResponseToken | None = None,
        tools: list[LanguageModel.Tool] | None = None,
        output_schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
        top_p: float = 1.0,
        max_tokens: int | None = None,
    ) -> tuple[LanguageModel.Context, LanguageModel.ResponseToken | None]:
        item = MockContextItem(
            role=LanguageModel.ContextItem.Role.ASSISTANT,
            content=LanguageModel.ContextItem.Content.TEXT("mock response"),
        )
        return [item], None


def make_discord_message(content="!ping", author_name="Codes", is_bot=False):
    """A raw discord.Message-shaped mock, for testing the DiscordMessage
    adapter that wraps it into the Message protocol."""
    msg = MagicMock(spec=discord.Message)
    msg.id = 123456789
    msg.content = content
    msg.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    msg.author.display_name = author_name
    msg.author.bot = is_bot
    return msg


@dataclass
class FakeMessage:
    """A Message protocol-conforming fake, decoupled from Discord."""
    author: str
    content: str
    timestamp: datetime = field(
        default=datetime(2026, 1, 1, tzinfo=timezone.utc)
    )


_UNSET = object()


def make_discord_interaction(channel=_UNSET):
    interaction = MagicMock(spec=discord.Interaction)
    interaction.id = 987654321
    interaction.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    interaction.channel = MagicMock() if channel is _UNSET else channel
    interaction.user.id = 222
    interaction.user.display_name = "Codes"
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    return interaction


def make_channel_with_history(messages: list) -> MagicMock:
    """A Historical[Message]-shaped fake yielding pre-built items, oblivious
    to Discord."""
    channel = MagicMock()

    async def _history(*, after=None, oldest_first=None, limit=None, **_kw):
        for message in messages[:limit]:
            yield message

    channel.history = MagicMock(side_effect=_history)
    return channel


def make_discord_channel(messages: list) -> MagicMock:
    """A discord.abc.Messageable-shaped fake, for use as interaction.channel
    (DiscordEventHandler checks `isinstance(channel, Messageable)`)."""
    channel = MagicMock(spec=Messageable)

    async def _history(*, after=None, oldest_first=None, limit=None, **_kw):
        for message in messages[:limit]:
            yield message

    channel.history = MagicMock(side_effect=_history)
    return channel
