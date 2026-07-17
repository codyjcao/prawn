#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.discord.DiscordEvent import DiscordEvent, InteractionReplyPayload
from prawn.discord.DiscordEventSource import DiscordEventSource
from tests.conftest import make_discord_interaction


async def test_send_outbound_event_replies_via_interaction_followup():
    source = DiscordEventSource(bot_token="test-token")
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(
                interaction=interaction,
                content=InteractionReplyPayload.Content(text="hello"),
            )
        )
    )

    await source.send_outbound_event(event)

    interaction.followup.send.assert_called_once_with("hello")
