#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import AsyncMock, MagicMock

import discord

from prawn.discord.DiscordEvent import DiscordEvent, ScheduleRequest
from prawn.discord.DiscordResponse import (
    DiscordResponse,
    LFGInviteResponse,
    LFGReadyResponse,
    LFGTimeoutResponse,
    RemindAckResponse,
    RemindMessageResponse,
    ScheduledEventOutput,
    ScheduleResponse,
)
from prawn.discord.DiscordResponseSink import DiscordResponseSink
from tests.conftest import make_discord_bot, make_discord_interaction


def make_sink(bot=None, queue=None) -> DiscordResponseSink:
    return DiscordResponseSink(
        bot=bot if bot is not None else make_discord_bot(),
        event_queue=queue if queue is not None else asyncio.Queue(),
    )


async def test_push_reply_sends_via_interaction_followup():
    sink = make_sink()
    interaction = make_discord_interaction()
    response = DiscordResponse(
        interaction=interaction,
        response_type=DiscordResponse.ResponseType.REPLY("hello"),
    )

    await sink.push(response)

    interaction.followup.send.assert_called_once_with("hello")


async def test_push_scheduled_sends_confirmation():
    bot = make_discord_bot()
    sink = make_sink(bot=bot)
    guild = MagicMock(spec=discord.Guild)
    scheduled_event = MagicMock(spec=discord.ScheduledEvent)
    scheduled_event.name = "Movie Night"
    scheduled_event.url = "https://discord.com/events/1/2"
    guild.create_scheduled_event = AsyncMock(return_value=scheduled_event)
    bot.fetch_guild = AsyncMock(return_value=guild)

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
        response_type=DiscordResponse.ResponseType.SCHEDULED(
            schedule_response
        ),
    )

    await sink.push(response)

    bot.fetch_guild.assert_awaited_once_with(123)
    guild.create_scheduled_event.assert_awaited_once()
    _, kwargs = guild.create_scheduled_event.call_args
    assert kwargs["entity_type"] == discord.EntityType.external
    assert kwargs["location"] == "the treehouse"

    sent_message = interaction.followup.send.call_args.args[0]
    assert "Movie Night" in sent_message
    assert "https://discord.com/events/1/2" in sent_message


async def test_push_remind_ack_sends_confirmation():
    sink = make_sink()
    interaction = make_discord_interaction()
    ack = RemindAckResponse(
        message="take out the trash",
        remind_at=discord.utils.utcnow(),
    )
    response = DiscordResponse(
        interaction=interaction,
        response_type=DiscordResponse.ResponseType.REMIND_ACK(ack),
    )

    await sink.push(response)

    sent_message = interaction.followup.send.call_args.args[0]
    assert "take out the trash" in sent_message


async def test_push_remind_message_sends_channel_message():
    channel = MagicMock(spec=discord.abc.Messageable)
    channel.send = AsyncMock()
    bot = make_discord_bot()
    bot.get_channel = MagicMock(return_value=None)
    bot.fetch_channel = AsyncMock(return_value=channel)
    sink = make_sink(bot=bot)

    response = DiscordResponse(
        response_type=DiscordResponse.ResponseType.REMIND_MESSAGE(
            RemindMessageResponse(
                channel_id=555, message="take out the trash"
            )
        ),
    )

    await sink.push(response)

    bot.fetch_channel.assert_awaited_once_with(555)
    channel.send.assert_awaited_once_with("take out the trash")


async def test_push_lfg_invite_sends_message_and_enqueues_posted_event():
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    sink = make_sink(queue=queue)
    interaction = make_discord_interaction()
    interaction.channel_id = 555
    sent_message = MagicMock()
    sent_message.id = 42
    sent_message.add_reaction = AsyncMock()
    interaction.followup.send = AsyncMock(return_value=sent_message)

    response = DiscordResponse(
        interaction=interaction,
        response_type=DiscordResponse.ResponseType.LFG_INVITE(
            LFGInviteResponse(
                game="Valorant", players=5, note=None, wait_minutes=45
            )
        ),
    )

    await sink.push(response)

    interaction.followup.send.assert_awaited_once()
    args, kwargs = interaction.followup.send.call_args
    assert "Valorant" in args[0]
    assert kwargs.get("wait") is True
    sent_message.add_reaction.assert_awaited_once_with("👍")

    queued_event = queue.get_nowait()
    assert queued_event.channel_id == 555
    assert queued_event.type.kind is DiscordEvent.EventType.LFG_POSTED
    assert queued_event.type.payload.message_id == 42
    assert queued_event.type.payload.game == "Valorant"
    assert queued_event.type.payload.players == 5
    assert queued_event.type.payload.wait_minutes == 45


async def test_push_lfg_ready_sends_channel_message():
    channel = MagicMock(spec=discord.abc.Messageable)
    channel.send = AsyncMock()
    bot = make_discord_bot()
    bot.get_channel = MagicMock(return_value=None)
    bot.fetch_channel = AsyncMock(return_value=channel)
    sink = make_sink(bot=bot)

    response = DiscordResponse(
        response_type=DiscordResponse.ResponseType.LFG_READY(
            LFGReadyResponse(channel_id=555, message="party's ready: <@1>")
        ),
    )

    await sink.push(response)

    bot.fetch_channel.assert_awaited_once_with(555)
    channel.send.assert_awaited_once_with("party's ready: <@1>")


async def test_push_lfg_timeout_sends_channel_message():
    channel = MagicMock(spec=discord.abc.Messageable)
    channel.send = AsyncMock()
    bot = make_discord_bot()
    bot.get_channel = MagicMock(return_value=None)
    bot.fetch_channel = AsyncMock(return_value=channel)
    sink = make_sink(bot=bot)

    response = DiscordResponse(
        response_type=DiscordResponse.ResponseType.LFG_TIMEOUT(
            LFGTimeoutResponse(
                channel_id=555, message="Sorry <@1>, everyone else is dead"
            )
        ),
    )

    await sink.push(response)

    bot.fetch_channel.assert_awaited_once_with(555)
    channel.send.assert_awaited_once_with(
        "Sorry <@1>, everyone else is dead"
    )
