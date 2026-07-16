#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord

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


def make_discord_message(
    content="!ping",
    guild_id: int | None = 333,
    channel_id=111,
    author_id=222,
    author_name="Codes",
    is_bot=False,
):
    msg = MagicMock(spec=discord.Message)
    msg.id = 123456789
    msg.content = content
    msg.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    msg.attachments = []
    msg.channel.id = channel_id
    msg.channel.name = "general"
    msg.author.id = author_id
    msg.author.display_name = author_name
    msg.author.bot = is_bot
    if guild_id is not None:
        msg.guild = MagicMock()
        msg.guild.id = guild_id
    else:
        msg.guild = None
    return msg


_UNSET = object()


def make_discord_interaction(channel_id=111, guild_id=333, channel=_UNSET):
    interaction = MagicMock(spec=discord.Interaction)
    interaction.id = 987654321
    interaction.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    interaction.channel_id = channel_id
    interaction.channel = MagicMock() if channel is _UNSET else channel
    interaction.user.id = 222
    interaction.user.display_name = "Codes"
    interaction.guild_id = guild_id
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    return interaction


def make_channel_with_history(messages: list) -> MagicMock:
    channel = MagicMock()

    async def _history(*, after=None, oldest_first=None, limit=None, **_kw):
        for message in messages[:limit]:
            yield message

    channel.history = MagicMock(side_effect=_history)
    return channel
