#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from datetime import datetime, timedelta, timezone

from prawn.util import InMemoryAsyncEventTimer


async def test_enqueue_at_returns_and_delivers_due_event():
    delivered = asyncio.Event()
    received = []

    async def handle_event(event):
        received.append(event)
        delivered.set()

    timer = InMemoryAsyncEventTimer(handle_event)
    await timer.enqueue_at(
        datetime.now(timezone.utc) - timedelta(seconds=1),
        "event",
    )
    await asyncio.wait_for(delivered.wait(), timeout=1)

    assert received == ["event"]


async def test_loads_pending_events():
    delivered = asyncio.Event()

    async def handle_event(_event):
        delivered.set()

    InMemoryAsyncEventTimer(
        handle_event,
        ((datetime.now() - timedelta(seconds=1), "event"),),
    )

    await asyncio.wait_for(delivered.wait(), timeout=1)
