#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock

from prawn_discord.adapters import InteractionBackedReplyable
from prawn_discord.DiscordEvent import (
    Author,
    Ask,
    DiscordEvent,
    FactCheck,
    Remind,
    ScheduleEvent,
    Summarize,
)
from prawn_discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler
from tests.conftest import make_discord_interaction


def make_handler():
    summarize = MagicMock()
    summarize.summarize = AsyncMock()
    ask = MagicMock()
    ask.ask = AsyncMock()
    fact_check = MagicMock()
    fact_check.fact_check = AsyncMock()
    remind = MagicMock()
    remind.schedule_reminder = AsyncMock()
    remind.deliver_reminder = AsyncMock()
    schedule = MagicMock()
    schedule.schedule_event = AsyncMock()
    guild_schedulable = MagicMock()
    replyable_factory = lambda interaction: InteractionBackedReplyable(
        interaction
    )
    sendable_factory = MagicMock(return_value=MagicMock())
    handler = DiscordQueuedEventHandler(
        summarize,
        ask,
        remind,
        schedule,
        guild_schedulable,
        replyable_factory,
        sendable_factory,
        fact_check_delegate=fact_check,
    )
    return (
        handler,
        summarize,
        ask,
        remind,
        schedule,
        guild_schedulable,
        fact_check,
    )


async def test_handles_summarize_with_reply_target():
    handler, summarize, *_ = make_handler()
    interaction = make_discord_interaction()

    await handler.handle(
        DiscordEvent.SUMMARIZE(Summarize.Payload(interaction, "2 hours"))
    )

    channel_id, author, timeframe, reply_target = (
        summarize.summarize.await_args.args
    )
    assert channel_id == interaction.channel_id
    assert author == Author(
        interaction.user.id,
        interaction.user.display_name,
    )
    assert timeframe == "2 hours"
    await reply_target.reply("summary")
    interaction.followup.send.assert_awaited_once_with("summary")


async def test_handles_ask_with_reply_target():
    handler, _, ask, *_ = make_handler()
    interaction = make_discord_interaction()
    request = Ask.Request("hello")

    await handler.handle(
        DiscordEvent.ASK(Ask.Payload(interaction, request))
    )

    author, dispatched_request, reply_target = (
        ask.ask.await_args.args
    )
    assert author == Author(
        interaction.user.id,
        interaction.user.display_name,
    )
    assert dispatched_request == request
    await reply_target.reply("answer")
    interaction.followup.send.assert_awaited_once_with("answer")


async def test_handles_fact_check_with_reply_target():
    handler, _, _, _, _, _, fact_check = make_handler()
    interaction = make_discord_interaction()
    request = FactCheck.Request(
        123,
        interaction.channel_id,
        "https://discord.com/channels/1/555/123",
        Author(333, "Alice"),
        "The claim",
        interaction.created_at,
        None,
    )

    await handler.handle(
        DiscordEvent.FACT_CHECK(FactCheck.Payload(interaction, request))
    )

    requester, dispatched_request, reply_target = (
        fact_check.fact_check.await_args.args
    )
    assert requester == Author(222, "Codes")
    assert dispatched_request == request
    await reply_target.reply("fact check")
    interaction.followup.send.assert_awaited_once_with("fact check")


async def test_handles_schedule_with_acknowledgement_target():
    handler, _, _, _, schedule, schedulable, _ = make_handler()
    interaction = make_discord_interaction()
    request = ScheduleEvent.Request(
        "movie night",
        "tomorrow",
        ScheduleEvent.Request.Location.OTHER("the treehouse"),
        None,
    )

    await handler.handle(
        DiscordEvent.SCHEDULE(ScheduleEvent.Payload(interaction, request))
    )

    target, author, dispatched_request, reply_target = (
        schedule.schedule_event.await_args.args
    )
    assert target is schedulable
    assert author == Author(
        interaction.user.id,
        interaction.user.display_name,
    )
    assert dispatched_request == request
    await reply_target.reply("scheduled")
    interaction.followup.send.assert_awaited_once_with("scheduled")


async def test_handles_remind_with_acknowledgement_target():
    handler, _, _, remind, *_ = make_handler()
    interaction = make_discord_interaction()
    request = Remind.Request("take a break", "in 10 minutes", None)

    await handler.handle(
        DiscordEvent.REMIND(Remind.Payload(interaction, request))
    )

    channel_id, author, dispatched_request, reply_target = (
        remind.schedule_reminder.await_args.args
    )
    assert channel_id == interaction.channel_id
    assert author == Author(
        interaction.user.id,
        interaction.user.display_name,
    )
    assert dispatched_request == request
    await reply_target.reply("reminder set")
    interaction.followup.send.assert_awaited_once_with("reminder set")


async def test_handles_reminder_delivery_without_an_interaction():
    handler, _, _, remind, *_ = make_handler()

    await handler.handle(
        DiscordEvent.REMIND_DELIVER(
            Remind.DeliverPayload(
                777,
                Author(222, "Codes"),
                "take a break",
            )
        )
    )

    message, channel, author = (
        remind.deliver_reminder.await_args.args
    )
    assert message == "take a break"
    assert channel is not None
    assert author == Author(222, "Codes")
