#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from prawn.managers.EventManager import EventManager


# EventManager doesn't require any particular request/response shape, so
# these tests use a minimal fake instead of a real DiscordEvent.
@dataclass
class FakeEvent:
    channel: int
    type: Any = None
    timestamp: datetime = field(
        default_factory=lambda: datetime(2026, 1, 1, tzinfo=timezone.utc)
    )


def make_inbound(channel=111, content="hi"):
    return FakeEvent(channel=channel, type=content)


def make_outbound():
    return FakeEvent(channel=111, type="response")


async def _one_event(event):
    yield event


async def _events(*events):
    for event in events:
        yield event


async def test_run_events_partitioned_forwards_response_to_sink():
    outbound = make_outbound()
    responder = MagicMock()
    responder.respond = AsyncMock(return_value=outbound)

    sink = MagicMock()
    sink.push = AsyncMock()

    manager = EventManager[FakeEvent, FakeEvent](
        responder=responder,
        source=_one_event(make_inbound()),
        sink=sink,
        partition_key=lambda e: e.channel,
    )
    await manager.run_events_partitioned()
    await asyncio.sleep(0)
    await manager.stop()

    sink.push.assert_called_once_with(outbound)


async def test_run_events_partitioned_skips_none_response():
    responder = MagicMock()
    responder.respond = AsyncMock(return_value=None)

    sink = MagicMock()
    sink.push = AsyncMock()

    manager = EventManager[FakeEvent, FakeEvent](
        responder=responder,
        source=_one_event(make_inbound()),
        sink=sink,
        partition_key=lambda e: e.channel,
    )
    await manager.run_events_partitioned()
    await asyncio.sleep(0)
    await manager.stop()

    sink.push.assert_not_called()


async def test_run_events_partitioned_requires_partition_key():
    responder = MagicMock()
    sink = MagicMock()

    manager = EventManager[FakeEvent, FakeEvent](
        responder=responder, source=_one_event(make_inbound()), sink=sink
    )

    with pytest.raises(ValueError, match="partition_key"):
        await manager.run_events_partitioned()


async def test_partitioned_dispatch_allows_concurrent_partitions():
    order = []
    a_started = asyncio.Event()
    release_a = asyncio.Event()
    b_done = asyncio.Event()

    async def respond(event):
        key = event.channel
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

    responder = MagicMock()
    responder.respond = AsyncMock(side_effect=respond)

    sink = MagicMock()
    sink.push = AsyncMock()
    event_a = make_inbound(channel=111)
    event_b = make_inbound(channel=222)

    manager = EventManager[FakeEvent, FakeEvent](
        responder=responder,
        source=_events(event_a, event_b),
        sink=sink,
        partition_key=lambda e: e.channel,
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

    async def respond(event):
        if event.type == "first":
            order.append("first-start")
            first_started.set()
            await release_first.wait()
            order.append("first-end")
        else:
            order.append("second-start")
            order.append("second-end")
        return None

    responder = MagicMock()
    responder.respond = AsyncMock(side_effect=respond)

    sink = MagicMock()
    sink.push = AsyncMock()
    event_first = make_inbound(channel=111, content="first")
    event_second = make_inbound(channel=111, content="second")

    manager = EventManager[FakeEvent, FakeEvent](
        responder=responder,
        source=_events(event_first, event_second),
        sink=sink,
        partition_key=lambda e: e.channel,
    )

    await manager.run_events_partitioned()
    await asyncio.wait_for(first_started.wait(), timeout=1)
    # second must not have started yet - it shares a partition with first
    assert order == ["first-start"]

    release_first.set()
    await asyncio.sleep(0)
    await manager.stop()

    assert order == ["first-start", "first-end", "second-start", "second-end"]
