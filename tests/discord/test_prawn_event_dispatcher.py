#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock

from prawn.discord.adapters import InteractionBackedReplyable
from prawn.discord.DiscordEvent import (
    Ask,
    DiscordEvent,
    Remind,
    ScheduleEvent,
    Summarize,
)
from prawn.discord.DiscordEventDispatcher import DiscordEventDispatcher
from tests.conftest import make_discord_interaction


def make_dispatcher():
    summarize = MagicMock()
    summarize.summarize = AsyncMock()
    ask = MagicMock()
    ask.ask = AsyncMock()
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
    dispatcher = DiscordEventDispatcher(
        summarize,
        ask,
        remind,
        schedule,
        guild_schedulable,
        replyable_factory,
        sendable_factory,
    )
    return (
        dispatcher,
        summarize,
        ask,
        remind,
        schedule,
        guild_schedulable,
    )


async def test_dispatches_summarize_with_reply_target():
    dispatcher, summarize, *_ = make_dispatcher()
    interaction = make_discord_interaction()

    await dispatcher.dispatch(
        DiscordEvent.SUMMARIZE(Summarize.Payload(interaction, "2 hours"))
    )

    channel_id, timeframe, reply_target = summarize.summarize.await_args.args
    assert channel_id == interaction.channel_id
    assert timeframe == "2 hours"
    await reply_target.reply("summary")
    interaction.followup.send.assert_awaited_once_with("summary")


async def test_dispatches_ask_with_reply_target():
    dispatcher, _, ask, *_ = make_dispatcher()
    interaction = make_discord_interaction()
    request = Ask.Request("hello", Ask.Request.Mode.GENERAL)

    await dispatcher.dispatch(
        DiscordEvent.ASK(Ask.Payload(interaction, request))
    )

    dispatched_request, reply_target = ask.ask.await_args.args
    assert dispatched_request == request
    await reply_target.reply("answer")
    interaction.followup.send.assert_awaited_once_with("answer")


async def test_dispatches_schedule_with_acknowledgement_target():
    dispatcher, _, _, _, schedule, schedulable = make_dispatcher()
    interaction = make_discord_interaction()
    request = ScheduleEvent.Request(
        "movie night",
        "tomorrow",
        ScheduleEvent.Request.Location.OTHER("the treehouse"),
        None,
    )

    await dispatcher.dispatch(
        DiscordEvent.SCHEDULE(ScheduleEvent.Payload(interaction, request))
    )

    target, dispatched_request, reply_target = (
        schedule.schedule_event.await_args.args
    )
    assert target is schedulable
    assert dispatched_request == request
    await reply_target.reply("scheduled")
    interaction.followup.send.assert_awaited_once_with("scheduled")


async def test_dispatches_remind_with_acknowledgement_target():
    dispatcher, _, _, remind, *_ = make_dispatcher()
    interaction = make_discord_interaction()
    request = Remind.Request("take a break", "in 10 minutes", None)

    await dispatcher.dispatch(
        DiscordEvent.REMIND(Remind.Payload(interaction, request))
    )

    channel_id, creator_id, dispatched_request, reply_target = (
        remind.schedule_reminder.await_args.args
    )
    assert channel_id == interaction.channel_id
    assert creator_id == interaction.user.id
    assert dispatched_request == request
    await reply_target.reply("reminder set")
    interaction.followup.send.assert_awaited_once_with("reminder set")


async def test_dispatches_reminder_delivery_without_an_interaction():
    dispatcher, _, _, remind, *_ = make_dispatcher()

    await dispatcher.dispatch(
        DiscordEvent.REMIND_DELIVER(
            Remind.DeliverPayload(777, 222, "take a break")
        )
    )

    message, channel, creator_id = remind.deliver_reminder.await_args.args
    assert message == "take a break"
    assert channel is not None
    assert creator_id == 222
