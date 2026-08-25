#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    RemindDeliverPayload,
)
from prawn.discord.responders import DiscordInvocation
from tests.conftest import make_discord_interaction


def test_constructs_invocation_from_interaction_backed_event():
    interaction = make_discord_interaction()
    interaction.channel_id = 123
    interaction.guild_id = 456
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )

    invocation = DiscordInvocation.from_event(event)

    assert invocation.interaction is interaction
    assert invocation.channel_id == 123
    assert invocation.guild_id == 456
    assert invocation.author_id == interaction.user.id
    assert invocation.author_name == interaction.user.display_name
    assert invocation.created_at == interaction.created_at


def test_invocation_rejects_event_without_interaction():
    event = DiscordEvent(
        channel_id=123,
        event_type=DiscordEvent.EventType.REMIND_DELIVER(
            RemindDeliverPayload(123, "hello")
        ),
    )

    with pytest.raises(
        ValueError,
        match="Interaction-backed event has no interaction",
    ):
        DiscordInvocation.from_event(event)
