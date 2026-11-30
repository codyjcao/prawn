#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import AsyncMock

import pytest

from prawn_discord.DiscordEvent import Ask, DiscordEvent, LFG
from prawn_discord.DiscordEventDispatcher import DiscordEventDispatcher
from tests.conftest import make_discord_interaction


def make_ask_event() -> DiscordEvent:
    interaction = make_discord_interaction()
    return DiscordEvent.ASK(
        Ask.Payload(
            interaction,
            Ask.Request("hello", Ask.Request.Mode.GENERAL),
        )
    )


def make_lfg_event() -> DiscordEvent:
    interaction = make_discord_interaction()
    return DiscordEvent.LFG(
        LFG.Payload(
            interaction,
            LFG.Request("Valorant", 5, None, None),
        )
    )


async def test_enqueues_non_lfg_events():
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    queued_handler = AsyncMock()
    lfg_handler = AsyncMock()
    dispatcher = DiscordEventDispatcher(
        queue,
        queued_handler,
        lfg_handler,
    )
    event = make_ask_event()

    await dispatcher.dispatch(event)

    assert await queue.get() is event
    queued_handler.assert_not_awaited()
    lfg_handler.assert_not_awaited()


async def test_handles_lfg_events_directly():
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    queued_handler = AsyncMock()
    lfg_handler = AsyncMock()
    dispatcher = DiscordEventDispatcher(
        queue,
        queued_handler,
        lfg_handler,
    )
    event = make_lfg_event()

    await dispatcher.dispatch(event)

    lfg_handler.assert_awaited_once_with(event.payload)
    queued_handler.assert_not_awaited()
    assert queue.empty()


async def test_run_processes_queued_events():
    queue: asyncio.Queue[DiscordEvent] = asyncio.Queue()
    handled = asyncio.Event()

    async def queued_handler(_event: DiscordEvent) -> None:
        handled.set()

    dispatcher = DiscordEventDispatcher(
        queue,
        queued_handler,
        AsyncMock(),
        num_workers=2,
    )
    run_task = asyncio.create_task(dispatcher.run())

    await dispatcher.dispatch(make_ask_event())
    await asyncio.wait_for(handled.wait(), timeout=1)

    run_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await run_task
