#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import AsyncMock, MagicMock

from prawn.managers.EventManager import EventManager
from prawn.discord.DiscordEvent import (
    AskCommandInvocation,
    DiscordEvent,
    InteractionReplyPayload,
)
from tests.conftest import make_discord_interaction


def make_inbound(channel_id=111, question="hi"):
    return DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=make_discord_interaction(channel_id=channel_id),
                content=AskCommandInvocation.Content(question=question),
            )
        )
    )


def make_outbound():
    return DiscordEvent(
        DiscordEvent.BackingItem.INTERACTION_REPLY(
            InteractionReplyPayload(
                interaction=make_discord_interaction(),
                content=InteractionReplyPayload.Content(text="response"),
            )
        )
    )


async def test_handle_event_returns_handler_response():
    outbound = make_outbound()
    handler = MagicMock()
    handler.handle = AsyncMock(return_value=outbound)
    manager = EventManager(handler=handler, source=MagicMock())

    result = await manager.handle_event(make_inbound())
    assert result is outbound


async def test_run_events_forwards_response_to_source():
    outbound = make_outbound()
    handler = MagicMock()
    handler.handle = AsyncMock(return_value=outbound)

    source = MagicMock()
    source.send_outbound_event = AsyncMock()
    source.events = lambda: _one_event(make_inbound())

    await EventManager(handler=handler, source=source).run_events()

    source.send_outbound_event.assert_called_once_with(outbound)


async def test_run_events_skips_none_response():
    handler = MagicMock()
    handler.handle = AsyncMock(return_value=None)

    source = MagicMock()
    source.send_outbound_event = AsyncMock()
    source.events = lambda: _one_event(make_inbound())

    await EventManager(handler=handler, source=source).run_events()

    source.send_outbound_event.assert_not_called()


async def _one_event(event):
    yield event


async def _events(*events):
    for event in events:
        yield event


async def test_partitioned_dispatch_allows_concurrent_partitions():
    order = []
    a_started = asyncio.Event()
    release_a = asyncio.Event()
    b_done = asyncio.Event()

    async def handle(event):
        key = event.channel_id
        if key == 111:
            order.append("a-start")
            a_started.set()
            await release_a.wait()
            order.append("a-end")
        else:
            order.append("b-start")
            order.append("b-end")
            b_done.set()
        return None

    handler = MagicMock()
    handler.handle = AsyncMock(side_effect=handle)

    source = MagicMock()
    source.send_outbound_event = AsyncMock()
    event_a = make_inbound(channel_id=111)
    event_b = make_inbound(channel_id=222)
    source.events = lambda: _events(event_a, event_b)

    manager = EventManager[DiscordEvent](
        handler=handler, source=source, partition_key=lambda e: e.channel_id
    )

    await manager.run_events_partitioned()
    await asyncio.wait_for(a_started.wait(), timeout=1)
    # partition B's worker must be able to finish while A is still blocked
    await asyncio.wait_for(b_done.wait(), timeout=1)

    release_a.set()
    await asyncio.sleep(0)
    await manager.stop()

    assert order == ["a-start", "b-start", "b-end", "a-end"]


async def test_partitioned_dispatch_serializes_same_partition():
    order = []
    first_started = asyncio.Event()
    release_first = asyncio.Event()

    async def handle(event):
        if event.data.content.item.question == "first":
            order.append("first-start")
            first_started.set()
            await release_first.wait()
            order.append("first-end")
        else:
            order.append("second-start")
            order.append("second-end")
        return None

    handler = MagicMock()
    handler.handle = AsyncMock(side_effect=handle)

    source = MagicMock()
    source.send_outbound_event = AsyncMock()
    event_first = make_inbound(channel_id=111, question="first")
    event_second = make_inbound(channel_id=111, question="second")
    source.events = lambda: _events(event_first, event_second)

    manager = EventManager[DiscordEvent](
        handler=handler, source=source, partition_key=lambda e: e.channel_id
    )

    await manager.run_events_partitioned()
    await asyncio.wait_for(first_started.wait(), timeout=1)
    # second must not have started yet - it shares a partition with first
    assert order == ["first-start"]

    release_first.set()
    await asyncio.sleep(0)
    await manager.stop()

    assert order == ["first-start", "first-end", "second-start", "second-end"]
