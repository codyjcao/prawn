#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.DiscordEventSource import DiscordEventSource
from tests.conftest import make_discord_bot, make_discord_interaction


async def test_aiter_yields_events_put_on_the_queue():
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    source = DiscordEventSource(bot=make_discord_bot(), event_queue=queue)

    event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.QUESTION("hi"),
    )
    await queue.put(event)

    received = await anext(aiter(source))
    assert received is event
