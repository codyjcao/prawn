#!/usr/bin/env python
# -*- coding: utf-8 -*-

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.abc import Messageable
from discord.ext import commands

from prawn.primitives import LanguageModel

def make_slash_command(builder, name: str, handler):
    bot = commands.Bot(
        command_prefix="", intents=discord.Intents.none()
    )
    builder.build(bot.tree, handler)
    command = bot.tree.get_command(name)
    assert command is not None
    return command.callback


@dataclass
class MockContextItem:
    # Pyright requires nested types to be present as class members to satisfy
    # a Protocol that defines them as nested classes.
    Role = LanguageModel.ContextItem.Role
    Content = LanguageModel.ContextItem.Content

    role: LanguageModel.ContextItem.Role
    content: LanguageModel.ContextItem.Content
    citation_items: tuple[LanguageModel.Citation, ...] = ()

    @property
    def citations(self) -> tuple[LanguageModel.Citation, ...]:
        return self.citation_items


class StubLanguageModel:
    @property
    def supports_images(self) -> bool:
        return True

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


class FakeTool(LanguageModel.Tool):
    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return f"Fake {self._name} tool"

    @property
    def arguments(self) -> list[LanguageModel.Tool.Argument]:
        return []

    async def execute(
        self, args: dict[str, Any]
    ) -> LanguageModel.Tool.Result:
        return LanguageModel.Tool.Result(f"{self._name} result")


class FakeToolMap:
    """A minimal MCPToolMap-shaped fake with observable dispatches."""

    def __init__(self, *tool_names: str):
        self._tools = [FakeTool(name) for name in tool_names]
        self.calls: list[tuple[str, dict[str, Any]]] = []

    @property
    def tools(self) -> list[LanguageModel.Tool]:
        return list(self._tools)

    async def __call__(
        self, name: str, args: dict[str, Any]
    ) -> LanguageModel.Tool.Result:
        self.calls.append((name, args))
        for tool in self._tools:
            if tool.name == name:
                return await tool.execute(args)
        raise AssertionError(f"unexpected tool call: {name}({args})")


def make_league_tool_map() -> FakeToolMap:
    return FakeToolMap("lol_test_tool")


def make_valorant_tool_map() -> FakeToolMap:
    return FakeToolMap("valorant_test_tool")


class StructuredStubLanguageModel(StubLanguageModel):
    """A LanguageModel stub that always returns a fixed structured payload,
    for testing session.output()-based code paths."""

    def __init__(self, structure: dict[str, Any]):
        self._structure = structure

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
            content=LanguageModel.ContextItem.Content.STRUCTURE(
                self._structure
            ),
        )
        return [item], None


def make_attachment(filename="cat.png", url=None, content_type="image/png"):
    """A raw discord.Attachment-shaped mock."""
    attachment = MagicMock(spec=discord.Attachment)
    attachment.filename = filename
    attachment.url = url or f"https://cdn.discord.example/{filename}"
    attachment.content_type = content_type
    return attachment


def make_discord_message(
    content="!ping",
    author_name="Codes",
    author_id=111,
    is_bot=False,
    attachments=(),
):
    """A raw discord.Message-shaped mock, for testing the DiscordMessage
    adapter that wraps it into the Message protocol."""
    msg = MagicMock(spec=discord.Message)
    msg.id = 123456789
    msg.content = content
    msg.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    msg.author.display_name = author_name
    msg.author.id = author_id
    msg.author.bot = is_bot
    msg.attachments = list(attachments)
    return msg


@dataclass
class FakeMessage:
    """A Message-conforming fake, decoupled from Discord."""

    @dataclass(frozen=True)
    class Content:
        text: str
        image_urls: tuple[str, ...] = ()

    author: str
    content: Content
    timestamp: datetime = field(
        default=datetime(2026, 1, 1, tzinfo=timezone.utc)
    )


_UNSET = object()


def make_discord_guild() -> MagicMock:
    """A discord.Guild-shaped mock, for use as interaction.guild."""
    guild = MagicMock(spec=discord.Guild)
    guild.create_scheduled_event = AsyncMock()
    return guild


def make_discord_interaction(channel=_UNSET, guild=_UNSET):
    interaction = MagicMock(spec=discord.Interaction)
    interaction.id = 987654321
    interaction.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    interaction.channel = MagicMock() if channel is _UNSET else channel
    interaction.channel_id = None if channel is None else 555
    interaction.guild = make_discord_guild() if guild is _UNSET else guild
    interaction.guild_id = None if guild is None else 444
    interaction.user.id = 222
    interaction.user.display_name = "Codes"
    interaction.is_expired.return_value = False
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    return interaction


def make_channel_with_history(messages: list) -> MagicMock:
    """A history source yielding Message-shaped items."""
    channel = MagicMock()

    async def _history(*, after=None, oldest_first=None, limit=None, **_kw):
        for message in messages[:limit]:
            yield message

    channel.fetch_history = MagicMock(side_effect=_history)
    return channel


def make_discord_channel(messages: list) -> MagicMock:
    """A discord.abc.Messageable-shaped fake, for use as the channel returned
    by bot.fetch_channel() (the commands module checks
    `isinstance(channel, Messageable)`)."""
    channel = MagicMock(spec=Messageable)

    async def _history(*, after=None, oldest_first=None, limit=None, **_kw):
        for message in messages[:limit]:
            yield message

    channel.history = MagicMock(side_effect=_history)
    return channel


def make_discord_bot(channel=_UNSET) -> MagicMock:
    """A discord.ext.commands.Bot-shaped fake, injected into
    DiscordEventRouter so it can fetch_channel/fetch_guild as needed
    instead of holding onto live objects."""
    bot = MagicMock()
    resolved_channel = make_discord_channel([]) if channel is _UNSET else channel
    bot.get_channel = MagicMock(return_value=None)
    bot.fetch_channel = AsyncMock(return_value=resolved_channel)
    return bot
