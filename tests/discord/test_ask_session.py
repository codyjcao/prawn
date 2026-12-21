from unittest.mock import AsyncMock, MagicMock

import pytest

from prawn.primitives import LanguageModel
from prawn.tools import LookupRiotIdTool
from prawn_discord.sessions.AskSession import AskSession
from prawn_discord.DiscordEvent import Author
from prawn_discord.sessions.DiscordSessionFactory import (
    SYSTEM_PROMPT,
    DiscordSessionFactory,
)
from tests.conftest import FakeToolMap, MockContextItem, StubLanguageModel

Role = LanguageModel.ContextItem.Role
Content = LanguageModel.ContextItem.Content


def model_response(content, token=None):
    return [MockContextItem(Role.ASSISTANT, content)], token


def route_response(capabilities):
    return model_response(
        Content.STRUCTURE({"capabilities": capabilities}), token=object()
    )


def make_workflow(*responses):
    model = MagicMock(wraps=StubLanguageModel())
    model.invoke = AsyncMock(side_effect=responses)
    league = FakeToolMap("lol_stats")
    valorant = FakeToolMap("valorant_stats")
    lookup = MagicMock(spec=LookupRiotIdTool)
    lookup.name = "lookup_riot_id"
    lookup.description = "Find a stored Riot ID"
    lookup.execute.return_value = LanguageModel.Tool.Result("Codes#NA1")
    workflow = AskSession(
        DiscordSessionFactory(model), league, valorant, lookup
    )
    return workflow, model.invoke, league, valorant, lookup


@pytest.mark.parametrize(
    ("question", "capabilities", "expected_tools"),
    [
        ("How do tides work?", [], []),
        ("What ranks are there?", [], []),
        ("Show Ahri's mid matchup stats", ["league_of_legends"], ["lol_stats"]),
        (
            "Show my last Valorant match",
            ["valorant", "riot_id"],
            ["valorant_stats", "lookup_riot_id"],
        ),
        ("What is my Riot ID?", ["riot_id"], ["lookup_riot_id"]),
        (
            "Compare my recent League and Valorant matches",
            ["league_of_legends", "valorant", "riot_id", "valorant"],
            ["lol_stats", "valorant_stats", "lookup_riot_id"],
        ),
    ],
)
async def test_ask_routes_question_then_answers_in_isolated_session(
    question, capabilities, expected_tools
):
    workflow, invoke, *_ = make_workflow(
        route_response(capabilities), model_response(Content.TEXT("answer"))
    )

    assert await workflow.answer(Author(222, "Codes"), question) == "answer"

    route_call, answer_call = [call.kwargs for call in invoke.await_args_list]
    router_system, router_question = route_call["context"]
    assert router_system.role is Role.SYSTEM
    assert router_question == MockContextItem(Role.USER, Content.TEXT(question))
    for tool_name in ("lol_stats", "valorant_stats", "lookup_riot_id"):
        assert tool_name in router_system.content.payload
    assert SYSTEM_PROMPT not in router_system.content.payload
    assert route_call["last_response_token"] is None
    assert route_call["tools"] is None
    assert route_call["output_schema"]["required"] == ["capabilities"]
    assert route_call["output_schema"]["additionalProperties"] is False

    assert answer_call["last_response_token"] is None
    assert [tool.name for tool in answer_call["tools"] or []] == expected_tools
    answer_context = answer_call["context"]
    assert answer_context[0] == MockContextItem(
        Role.SYSTEM, Content.TEXT(SYSTEM_PROMPT)
    )
    assert answer_context[-1] == MockContextItem(
        Role.USER, Content.TEXT(f"[Codes (222)] {question}")
    )
    assert all(item.role is Role.SYSTEM for item in answer_context[:-1])
    assert router_system not in answer_context
    assert len(answer_context[1:-1]) == len(set(capabilities))


async def test_ask_keeps_consecutive_requests_isolated():
    workflow, invoke, *_ = make_workflow(
        route_response(["riot_id"]),
        model_response(Content.TEXT("first answer"), token=object()),
        route_response([]),
        model_response(Content.TEXT("second answer")),
    )

    author = Author(222, "Codes")
    assert await workflow.answer(author, "What is my Riot ID?") == "first answer"
    assert await workflow.answer(author, "Hello") == "second answer"

    second_route, second_answer = [
        call.kwargs for call in invoke.await_args_list[2:]
    ]
    assert second_route["context"][-1].content.payload == "Hello"
    assert second_answer["context"][-1].content.payload == "[Codes (222)] Hello"
    assert second_answer["tools"] is None
    for invocation in (second_route, second_answer):
        assert invocation["last_response_token"] is None
        assert len(invocation["context"]) == 2


@pytest.mark.parametrize(
    "router_response",
    [
        RuntimeError("model unavailable"),
        route_response(["unknown_capability"]),
    ],
)
async def test_ask_logs_routing_failure_and_falls_back(router_response, caplog):
    workflow, invoke, *_ = make_workflow(
        router_response, model_response(Content.TEXT("general answer"))
    )

    assert await workflow.answer(Author(222, None), "Hello") == "general answer"
    answer_call = invoke.await_args.kwargs
    assert answer_call["tools"] is None
    assert answer_call["context"][-1].content.payload == (
        "[NO AUTHOR NAME (222)] Hello"
    )
    assert "Ask routing failed" in caplog.text


async def test_ask_dispatches_selected_tools():
    workflow, invoke, league, valorant, lookup = make_workflow(
        route_response(["league_of_legends", "riot_id"]),
        model_response(
            Content.TOOL_CALL(("lookup", "lookup_riot_id", {"discord_id": 222}))
        ),
        model_response(
            Content.TOOL_CALL(("stats", "lol_stats", {"id": "Codes#NA1"}))
        ),
        model_response(Content.TEXT("Done")),
    )

    answer = await workflow.answer(Author(222, "Codes"), "How did I do in League?")

    assert answer == "Done"
    lookup.execute.assert_awaited_once_with({"discord_id": 222})
    assert league.calls == [("lol_stats", {"id": "Codes#NA1"})]
    assert valorant.calls == []
    final_context = invoke.await_args.kwargs["context"]
    assert final_context[-1].content.kind is Content.TOOL_RESULT


async def test_ask_rejects_calls_to_unselected_tools():
    workflow, _, league, valorant, lookup = make_workflow(
        route_response(["league_of_legends"]),
        model_response(Content.TOOL_CALL(("call", "valorant_stats", {}))),
    )

    with pytest.raises(
        ValueError, match="valorant_stats is not an available tool"
    ):
        await workflow.answer(Author(222, "Codes"), "How is Ahri doing this patch?")

    assert league.calls == []
    assert valorant.calls == []
    lookup.execute.assert_not_awaited()


def test_ask_rejects_duplicate_tool_names():
    lookup = MagicMock(spec=LookupRiotIdTool)
    lookup.name = "lookup_riot_id"
    with pytest.raises(ValueError, match="Duplicate ask tool name: stats"):
        AskSession(
            DiscordSessionFactory(MagicMock()),
            FakeToolMap("stats"),
            FakeToolMap("stats"),
            lookup,
        )
