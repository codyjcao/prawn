#!/usr/bin/env python
# -*- coding: utf-8 -*-

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import discord

from prawn.discord.delegates.ConcreteRemindDelegate import (
    ConcreteRemindDelegate,
    ReminderOutput,
)
from prawn.discord.DiscordEvent import Author, DiscordEvent, Remind


def make_delegate(reminder_output: ReminderOutput):
    session = MagicMock()
    session.input = AsyncMock()
    session.output = AsyncMock(return_value=reminder_output)
    event_timer = MagicMock()
    event_timer.enqueue_at = AsyncMock()
    session_factory = MagicMock(return_value=session)
    delegate = ConcreteRemindDelegate(
        session_factory,
        event_timer,
    )
    return delegate, session, session_factory, event_timer


async def test_schedules_delivery_and_acknowledges_resolved_time():
    remind_at = datetime(2026, 9, 10, 16, 30, tzinfo=timezone.utc)
    delegate, session, session_factory, event_timer = make_delegate(
        ReminderOutput("take a break", remind_at)
    )
    reply_target = MagicMock()
    reply_target.reply = AsyncMock()

    await delegate.schedule_reminder(
        777,
        Author(222, "Codes"),
        Remind.Request("take a break", "in 10 minutes", None),
        reply_target,
    )

    prompt = session.input.await_args.args[0]
    assert "take a break" in prompt
    assert prompt.startswith("[Codes (222)]")
    assert "in 10 minutes" in prompt
    assert "(none provided)" in prompt
    session.output.assert_awaited_once_with(ReminderOutput)

    scheduled_at, event = event_timer.enqueue_at.await_args.args
    assert scheduled_at == remind_at
    assert event.kind is DiscordEvent.REMIND_DELIVER
    assert event.payload == Remind.DeliverPayload(
        777,
        Author(222, "Codes"),
        "take a break",
    )
    formatted_time = discord.utils.format_dt(remind_at, style="f")
    reply_target.reply.assert_awaited_once_with(
        f'I\'ll remind you about "take a break" at {formatted_time}.'
    )
    session_factory.assert_called_once_with()


async def test_delivers_reminder_with_creator_mention():
    delegate, _, session_factory, _ = make_delegate(
        ReminderOutput(
            "take a break",
            datetime(2026, 9, 10, tzinfo=timezone.utc),
        )
    )
    channel = MagicMock()
    channel.send = AsyncMock()

    await delegate.deliver_reminder(
        "take a break", channel, Author(222, "Codes")
    )

    channel.send.assert_awaited_once_with("<@222> take a break")
    session_factory.assert_not_called()
