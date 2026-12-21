#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock

from prawn_discord.sessions.AskSession import AskSession
from prawn_discord.delegates import ConcreteAskDelegate
from prawn_discord.DiscordEvent import Ask, Author


async def test_ask_delegate_replies_with_session_answer():
    session = MagicMock(spec=AskSession)
    session.answer.return_value = "answer"
    reply_target = MagicMock(reply=AsyncMock())
    delegate = ConcreteAskDelegate(session)
    author = Author(222, "Codes")
    request = Ask.Request("How are you?")

    await delegate.ask(author, request, reply_target)

    session.answer.assert_awaited_once_with(author, request.question)
    reply_target.reply.assert_awaited_once_with("answer")
