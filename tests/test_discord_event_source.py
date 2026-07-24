#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import MagicMock

import discord
import pytest

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.DiscordEventSource import DiscordEventSource
from tests.conftest import make_discord_interaction


async def test_send_outbound_event_replies_via_interaction_followup():
    source = DiscordEventSource(bot_token="test-token")
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.REPLY("hello"),
    )

    await source.send_outbound_event(event)

    interaction.followup.send.assert_called_once_with("hello")


async def test_send_outbound_event_sends_scheduled_confirmation():
    source = DiscordEventSource(bot_token="test-token")
    interaction = make_discord_interaction()
    scheduled_event = MagicMock(spec=discord.ScheduledEvent)
    scheduled_event.name = "Movie Night"
    scheduled_event.url = "https://discord.com/events/1/2"
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULED(scheduled_event),
    )

    await source.send_outbound_event(event)

    sent_message = interaction.followup.send.call_args.args[0]
    assert "Movie Night" in sent_message
    assert "https://discord.com/events/1/2" in sent_message


async def test_send_outbound_event_rejects_unsupported_events():
    source = DiscordEventSource(bot_token="test-token")
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )

    with pytest.raises(ValueError, match="does not support"):
        await source.send_outbound_event(event)
