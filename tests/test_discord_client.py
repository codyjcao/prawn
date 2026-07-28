#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    ScheduledEventOutput,
    ScheduleRequest,
    ScheduleResponse,
)
from prawn.discord.DiscordClient import DiscordClient
from tests.conftest import make_discord_interaction


def make_client() -> DiscordClient:
    return DiscordClient(
        intents=discord.Intents.default(), bot_token="test-token"
    )


async def test_push_reply_sends_via_interaction_followup():
    client = make_client()
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.REPLY("hello"),
    )

    await client.push(event)

    interaction.followup.send.assert_called_once_with("hello")


async def test_push_scheduled_sends_confirmation():
    client = make_client()
    guild = MagicMock(spec=discord.Guild)
    scheduled_event = MagicMock(spec=discord.ScheduledEvent)
    scheduled_event.name = "Movie Night"
    scheduled_event.url = "https://discord.com/events/1/2"
    guild.create_scheduled_event = AsyncMock(return_value=scheduled_event)
    client._DiscordClient__bot.fetch_guild = AsyncMock(return_value=guild)

    interaction = make_discord_interaction()
    response = ScheduleResponse(
        guild_id=123,
        location=ScheduleRequest.Location.OTHER("the treehouse"),
        output=ScheduledEventOutput(
            name="Movie Night",
            description="Watching movies",
            start_time=discord.utils.utcnow(),
            duration_minutes=90,
        ),
    )
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULED(response),
    )

    await client.push(event)

    client._DiscordClient__bot.fetch_guild.assert_awaited_once_with(123)
    guild.create_scheduled_event.assert_awaited_once()
    _, kwargs = guild.create_scheduled_event.call_args
    assert kwargs["entity_type"] == discord.EntityType.external
    assert kwargs["location"] == "the treehouse"

    sent_message = interaction.followup.send.call_args.args[0]
    assert "Movie Night" in sent_message
    assert "https://discord.com/events/1/2" in sent_message


async def test_push_rejects_unsupported_events():
    client = make_client()
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )

    with pytest.raises(ValueError, match="does not support"):
        await client.push(event)
