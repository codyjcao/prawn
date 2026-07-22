#!/usr/bin/env python
# -*- coding: utf-8 -*-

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


async def test_send_outbound_event_rejects_non_reply_events():
    source = DiscordEventSource(bot_token="test-token")
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )

    with pytest.raises(ValueError, match="INTERACTION_REPLY"):
        await source.send_outbound_event(event)
