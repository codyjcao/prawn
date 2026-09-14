#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest

from prawn.discord.DiscordEvent import (
    Ask,
    DiscordEvent,
    LFG,
    Remind,
    ScheduleEvent,
    Summarize,
)
from tests.conftest import make_discord_interaction


def test_interaction_backed_variants_expose_their_channel_id():
    interaction = make_discord_interaction()
    request = Ask.Request("what do you think?", Ask.Request.Mode.GENERAL)

    event = DiscordEvent.ASK(Ask.Payload(interaction, request))

    assert event.kind is DiscordEvent.ASK
    assert event.payload == Ask.Payload(interaction, request)
    assert event.channel_id == interaction.channel_id


def test_delivery_variant_exposes_its_channel_id():
    event = DiscordEvent.REMIND_DELIVER(
        Remind.DeliverPayload(
            channel_id=777,
            creator_id=222,
            message="take a break",
        )
    )

    assert event.kind is DiscordEvent.REMIND_DELIVER
    assert event.channel_id == 777


def test_payload_shapes_require_interactions_for_user_commands():
    interaction = make_discord_interaction()

    events = (
        DiscordEvent.SUMMARIZE(Summarize.Payload(interaction, None)),
        DiscordEvent.ASK(
            Ask.Payload(
                interaction,
                Ask.Request("hello", Ask.Request.Mode.GENERAL),
            )
        ),
        DiscordEvent.SCHEDULE(
            ScheduleEvent.Payload(
                interaction,
                ScheduleEvent.Request(
                    "movie night",
                    "tomorrow",
                    ScheduleEvent.Request.Location.OTHER("the treehouse"),
                    None,
                ),
            )
        ),
        DiscordEvent.REMIND(
            Remind.Payload(
                interaction,
                Remind.Request("take a break", "in 10 minutes", None),
            )
        ),
        DiscordEvent.LFG(
            LFG.Payload(
                interaction,
                LFG.Request("Valorant", 5, None, None),
            )
        ),
    )

    assert all(event.payload.interaction is interaction for event in events)


def test_channel_id_rejects_an_interaction_without_a_channel():
    interaction = make_discord_interaction(channel=None)
    event = DiscordEvent.SUMMARIZE(Summarize.Payload(interaction, None))

    with pytest.raises(ValueError, match="no channel id"):
        _ = event.channel_id


def test_remind_payload_reads_creator_id_from_interaction():
    interaction = make_discord_interaction()
    payload = Remind.Payload(
        interaction,
        Remind.Request("take a break", None, None),
    )

    assert payload.creator_id == interaction.user.id
