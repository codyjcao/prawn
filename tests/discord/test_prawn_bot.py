#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import discord

from prawn.discord.PrawnBot import PrawnBot


async def test_start_returns_when_ready_and_stop_awaits_connection_task():
    close_requested = asyncio.Event()

    async def run_until_closed(_token: str) -> None:
        await close_requested.wait()

    async def close() -> None:
        close_requested.set()

    bot = MagicMock()
    bot.event.side_effect = lambda callback: callback
    bot.start = AsyncMock(side_effect=run_until_closed)
    bot.wait_until_ready = AsyncMock()
    bot.close = AsyncMock(side_effect=close)
    bot.tree.sync = AsyncMock()

    with patch(
        "prawn.discord.PrawnBot.commands.Bot", return_value=bot
    ):
        prawn_bot = PrawnBot(
            intents=discord.Intents.none(), token="test-token"
        )

    await prawn_bot.start()

    bot.start.assert_awaited_once_with("test-token")
    bot.wait_until_ready.assert_awaited_once()
    bot.tree.sync.assert_awaited_once_with(guild=None)
    assert not close_requested.is_set()

    await prawn_bot.stop()

    bot.close.assert_awaited_once()
    assert close_requested.is_set()
