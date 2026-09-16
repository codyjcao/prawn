#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, MagicMock, call

from prawn.discord.delegates import ConcreteAskDelegate
from prawn.discord.DiscordEvent import Ask, Author
from prawn.primitives import LanguageModel
from tests.conftest import FakeToolMap


def make_session(response: str = "answer"):
    session = MagicMock()
    session.input = AsyncMock()
    session.respond = AsyncMock(return_value=response)
    return session


def make_reply_target():
    target = MagicMock()
    target.reply = AsyncMock()
    return target


def make_session_factory(session):
    return MagicMock(return_value=session)


async def test_general_ask_uses_no_mode_tools():
    session = make_session()
    reply_target = make_reply_target()
    session_factory = make_session_factory(session)
    delegate = ConcreteAskDelegate(session_factory, {})

    await delegate.ask(
        Author(222, "Codes"),
        Ask.Request("How are you?", Ask.Request.Mode.GENERAL),
        reply_target,
    )

    session.input.assert_awaited_once_with("[Codes (222)] How are you?")
    session.respond.assert_awaited_once_with(
        tool_caller=None,
        tools=None,
    )
    reply_target.reply.assert_awaited_once_with("answer")
    session_factory.assert_called_once_with()


async def test_specialized_ask_adds_prompt_and_tool_map():
    session = make_session("specialized answer")
    reply_target = make_reply_target()
    tool_map = FakeToolMap("lookup_player")
    session_factory = make_session_factory(session)
    delegate = ConcreteAskDelegate(
        session_factory,
        {Ask.Request.Mode.LOL: tool_map},
    )

    await delegate.ask(
        Author(222, "Codes"),
        Ask.Request("Check this summoner", Ask.Request.Mode.LOL),
        reply_target,
    )

    assert session.input.await_args_list == [
        call(
            ConcreteAskDelegate.MODE_PROMPTS[Ask.Request.Mode.LOL],
            role=LanguageModel.ContextItem.Role.SYSTEM,
        ),
        call("[Codes (222)] Check this summoner"),
    ]
    session.respond.assert_awaited_once_with(
        tool_caller=tool_map,
        tools=tool_map.tools,
    )
    reply_target.reply.assert_awaited_once_with("specialized answer")
    session_factory.assert_called_once_with()


async def test_each_ask_uses_a_fresh_session():
    first_session = make_session("first")
    second_session = make_session("second")
    session_factory = MagicMock(
        side_effect=(first_session, second_session)
    )
    delegate = ConcreteAskDelegate(session_factory, {})
    request = Ask.Request("How are you?", Ask.Request.Mode.GENERAL)

    await delegate.ask(Author(222, "Codes"), request, make_reply_target())
    await delegate.ask(Author(222, "Codes"), request, make_reply_target())

    assert session_factory.call_count == 2
    first_session.input.assert_awaited_once_with(
        "[Codes (222)] How are you?"
    )
    second_session.input.assert_awaited_once_with(
        "[Codes (222)] How are you?"
    )


async def test_ask_handles_an_unavailable_display_name():
    session = make_session()
    delegate = ConcreteAskDelegate(make_session_factory(session), {})

    await delegate.ask(
        Author(222, None),
        Ask.Request("How are you?", Ask.Request.Mode.GENERAL),
        make_reply_target(),
    )

    session.input.assert_awaited_once_with(
        "[NO AUTHOR (222)] How are you?"
    )
