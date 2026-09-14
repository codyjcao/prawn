#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import logging

import pytest

from prawn.event_drainers import EventDrainer


async def cancel_drainer(task: asyncio.Task[None]) -> None:
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


def test_rejects_non_positive_worker_count():
    queue: asyncio.Queue[str] = asyncio.Queue()

    with pytest.raises(ValueError):
        EventDrainer(queue, lambda _: asyncio.sleep(0), str, num_workers=0)


async def test_one_worker_drains_and_acknowledges_events():
    queue: asyncio.Queue[str] = asyncio.Queue()
    handled: list[str] = []

    async def handle(event: str) -> None:
        handled.append(event)

    drainer = EventDrainer(queue, handle, str)
    run_task = asyncio.create_task(drainer.run())
    await queue.put("event")

    await asyncio.wait_for(queue.join(), timeout=1)
    await cancel_drainer(run_task)

    assert handled == ["event"]


async def test_workers_handle_events_concurrently():
    queue: asyncio.Queue[int] = asyncio.Queue()
    both_started = asyncio.Event()
    release = asyncio.Event()
    started = 0

    async def handle(_event: int) -> None:
        nonlocal started
        started += 1
        if started == 2:
            both_started.set()
        await release.wait()

    drainer = EventDrainer(queue, handle, str, num_workers=2)
    run_task = asyncio.create_task(drainer.run())
    await queue.put(1)
    await queue.put(2)

    await asyncio.wait_for(both_started.wait(), timeout=1)
    release.set()
    await asyncio.wait_for(queue.join(), timeout=1)
    await cancel_drainer(run_task)


async def test_handler_and_formatter_failures_do_not_kill_worker(caplog):
    queue: asyncio.Queue[str] = asyncio.Queue()
    handled = asyncio.Event()

    async def handle(event: str) -> None:
        if event == "bad":
            raise ValueError("handler failed")
        handled.set()

    def describe(_event: str) -> str:
        raise ValueError("formatter failed")

    drainer = EventDrainer(queue, handle, describe)
    run_task = asyncio.create_task(drainer.run())
    await queue.put("bad")
    await queue.put("good")

    with caplog.at_level(logging.ERROR):
        await asyncio.wait_for(handled.wait(), timeout=1)
        await asyncio.wait_for(queue.join(), timeout=1)
    await cancel_drainer(run_task)

    assert "Error formatting event for logging" in caplog.text
    assert "Error handling event: <str>" in caplog.text


async def test_rejects_concurrent_run_calls():
    queue: asyncio.Queue[str] = asyncio.Queue()
    drainer = EventDrainer(queue, lambda _: asyncio.sleep(0), str)
    run_task = asyncio.create_task(drainer.run())
    await asyncio.sleep(0)

    with pytest.raises(RuntimeError, match="already running"):
        await drainer.run()

    await cancel_drainer(run_task)


async def test_unexpected_worker_failure_propagates():
    class BrokenQueue:
        async def get(self) -> str:
            raise RuntimeError("queue failed")

        def task_done(self) -> None:
            raise AssertionError("No event was retrieved")

    async def handle(_event: str) -> None:
        raise AssertionError("No event should be handled")

    drainer = EventDrainer(BrokenQueue(), handle, str)

    with pytest.raises(RuntimeError, match="queue failed"):
        await drainer.run()
