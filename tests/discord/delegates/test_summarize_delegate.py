#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock

from prawn.primitives import LanguageModel
from prawn_discord.delegates import ConcreteSummarizeDelegate
from prawn_discord.DiscordEvent import Author
from prawn.tools import FetchMessageHistoryTool


def make_session(response: str = "summary"):
    session = MagicMock()
    session.input = AsyncMock()
    session.respond = AsyncMock(
        return_value=LanguageModel.Response(text=response)
    )
    return session


def make_reply_target():
    target = MagicMock()
    target.reply = AsyncMock()
    return target


async def test_summarize_uses_history_tool_and_replies():
    session = make_session()
    reply_target = make_reply_target()
    channel = MagicMock()
    channel_fetcher = MagicMock()
    channel_fetcher.fetch = AsyncMock(return_value=channel)
    session_factory = MagicMock(return_value=session)
    delegate = ConcreteSummarizeDelegate(
        session_factory,
        channel_fetcher,
    )

    await delegate.summarize(
        777, Author(222, "Codes"), "2 hours", reply_target
    )

    channel_fetcher.fetch.assert_awaited_once_with(777)
    prompt = session.input.await_args.args[0]
    assert "2 hours" in prompt
    assert prompt.startswith("[Codes (222)]")
    assert "fetch_message_history" in prompt

    kwargs = session.respond.await_args.kwargs
    assert len(kwargs["tools"]) == 1
    assert isinstance(kwargs["tools"][0], FetchMessageHistoryTool)
    assert kwargs["tool_caller"] is not None
    reply_target.reply.assert_awaited_once_with("summary")
    session_factory.assert_called_once_with()


async def test_summarize_supplies_a_default_timeframe():
    session = make_session()
    channel_fetcher = MagicMock()
    channel_fetcher.fetch = AsyncMock(return_value=MagicMock())
    delegate = ConcreteSummarizeDelegate(
        MagicMock(return_value=session),
        channel_fetcher,
    )

    await delegate.summarize(
        777, Author(222, "Codes"), None, make_reply_target()
    )

    assert "last hour" in session.input.await_args.args[0]


async def test_summarize_replies_when_channel_cannot_be_fetched():
    session = make_session()
    reply_target = make_reply_target()
    channel_fetcher = MagicMock()
    channel_fetcher.fetch = AsyncMock(side_effect=ValueError("no channel"))
    session_factory = MagicMock(return_value=session)
    delegate = ConcreteSummarizeDelegate(
        session_factory,
        channel_fetcher,
    )

    await delegate.summarize(
        777, Author(222, "Codes"), "2 hours", reply_target
    )

    session.input.assert_not_awaited()
    session.respond.assert_not_awaited()
    session_factory.assert_not_called()
    reply_target.reply.assert_awaited_once_with(
        "Channel does not have message history."
    )
