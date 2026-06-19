from dataclasses import dataclass
from datetime import datetime, timezone
from unittest.mock import MagicMock

import discord

from prawn.primitives import LanguageModel


@dataclass
class MockContextItem:
    role: LanguageModel.ContextItem.Role
    content: LanguageModel.ContextItem.Content


class StubLanguageModel:
    def make_context_item(self, role, content):
        return MockContextItem(role=role, content=content)

    async def invoke(self, context, last_response_token=None, tools=None,
                     output_schema=None, **kwargs):
        item = MockContextItem(
            role=LanguageModel.ContextItem.Role.ASSISTANT,
            content=LanguageModel.ContextItem.Content.TEXT("mock response"),
        )
        return [item], None


def make_discord_message(content="!ping", guild_id=333):
    msg = MagicMock(spec=discord.Message)
    msg.id = 123456789
    msg.content = content
    msg.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    msg.attachments = []
    msg.channel.id = 111
    msg.author.id = 222
    msg.author.bot = False
    if guild_id is not None:
        msg.guild = MagicMock()
        msg.guild.id = guild_id
    else:
        msg.guild = None
    return msg
