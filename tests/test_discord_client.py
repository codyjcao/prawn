#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock

import discord

from prawn.discord.DiscordEvent import ScheduleRequest
from prawn.discord.DiscordResponse import (
    DiscordResponse,
    ReminderOutput,
    RemindResponse,
    ScheduledEventOutput,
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
    response = DiscordResponse(
        interaction=interaction,
        kind=DiscordResponse.Kind.REPLY("hello"),
    )

    await client.push(response)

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
    schedule_response = ScheduleResponse(
        guild_id=123,
        location=ScheduleRequest.Location.OTHER("the treehouse"),
        output=ScheduledEventOutput(
            name="Movie Night",
            description="Watching movies",
            start_time=discord.utils.utcnow(),
            duration_minutes=90,
        ),
    )
    response = DiscordResponse(
        interaction=interaction,
        kind=DiscordResponse.Kind.SCHEDULED(schedule_response),
    )

    await client.push(response)

    client._DiscordClient__bot.fetch_guild.assert_awaited_once_with(123)
    guild.create_scheduled_event.assert_awaited_once()
    _, kwargs = guild.create_scheduled_event.call_args
    assert kwargs["entity_type"] == discord.EntityType.external
    assert kwargs["location"] == "the treehouse"

    sent_message = interaction.followup.send.call_args.args[0]
    assert "Movie Night" in sent_message
    assert "https://discord.com/events/1/2" in sent_message


async def test_push_reminded_sends_confirmation_and_schedules_delivery():
    client = make_client()
    channel = MagicMock(spec=discord.abc.Messageable)
    channel.send = AsyncMock()
    client._DiscordClient__bot.get_channel = MagicMock(return_value=None)
    client._DiscordClient__bot.fetch_channel = AsyncMock(
        return_value=channel
    )

    interaction = make_discord_interaction()
    remind_response = RemindResponse(
        channel_id=555,
        output=ReminderOutput(
            message="take out the trash",
            remind_at=discord.utils.utcnow(),
        ),
    )
    response = DiscordResponse(
        interaction=interaction,
        kind=DiscordResponse.Kind.REMINDED(remind_response),
    )

    await client.push(response)

    sent_message = interaction.followup.send.call_args.args[0]
    assert "take out the trash" in sent_message

    # push() must not block on the delay itself - it hands the sleep off
    # to a background task instead of awaiting it inline.
    tasks = list(client._DiscordClient__background_tasks)
    assert len(tasks) == 1
    await tasks[0]

    client._DiscordClient__bot.fetch_channel.assert_awaited_once_with(555)
    channel.send.assert_awaited_once_with("take out the trash")
