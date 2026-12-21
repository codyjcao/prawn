from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

from prawn.primitives import LanguageModel
from prawn.tools import LookupRiotIdTool
from prawn_discord.DiscordEvent import Author, FactCheck
from prawn_discord.sessions.FactCheckSession import (
    FactCheckAssessment,
    FactCheckSession,
    FactCheckStatus,
    Verdict,
)
from tests.conftest import FakeToolMap


def make_request() -> FactCheck.Request:
    return FactCheck.Request(
        message_id=123,
        channel_id=555,
        message_url="https://discord.com/channels/1/555/123",
        author=Author(333, "Alice"),
        text="The patch doubled the cooldown.",
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        reply_to_message_id=None,
    )


def make_session(assessment: FactCheckAssessment):
    session = MagicMock()
    session.respond = AsyncMock(
        return_value=LanguageModel.Response(
            text="Research memo",
            citations=(
                LanguageModel.Citation(
                    url="https://example.com/patch", title="Patch notes"
                ),
            ),
        )
    )
    session.output = AsyncMock(return_value=assessment)
    session.input = AsyncMock()
    return session


def make_workflow(assessment: FactCheckAssessment):
    session = make_session(assessment)
    session_factory = MagicMock(return_value=session)
    lookup = MagicMock(spec=LookupRiotIdTool)
    lookup.name = "lookup_riot_id"
    lookup.description = "Find a Riot ID"
    lookup.execute = AsyncMock(
        return_value=LanguageModel.Tool.Result("Alice#NA1")
    )
    workflow = FactCheckSession(
        session_factory,
        FakeToolMap("lol_stats"),
        FakeToolMap("valorant_stats"),
        lookup,
    )
    return workflow, session_factory, session


async def test_fact_check_returns_assessment_and_web_citations():
    workflow, session_factory, session = make_workflow(
        FactCheckAssessment(
            status="complete",
            claim="The patch doubled the cooldown.",
            verdict="supported",
            explanation="The patch notes show the cooldown changing from 5 to 10 seconds.",
        )
    )

    result = await workflow.check(make_request())

    assert result.status is FactCheckStatus.COMPLETE
    assert result.verdict is Verdict.SUPPORTED
    assert result.claim == "The patch doubled the cooldown."
    assert result.citations[0].url == "https://example.com/patch"
    session_factory.assert_called_once()
    session.respond.assert_awaited_once()
    assert {tool.name for tool in session.respond.await_args.kwargs["tools"]} == {
        "lol_stats", "valorant_stats", "lookup_riot_id"
    }


async def test_fact_check_preserves_non_verdict_statuses():
    workflow, _, _ = make_workflow(
        FactCheckAssessment(
            status="no_checkable_claim",
            claim=None,
            verdict=None,
            explanation="The message expresses an opinion without a factual assertion.",
        )
    )

    result = await workflow.check(make_request())

    assert result.status is FactCheckStatus.NO_CHECKABLE_CLAIM
    assert result.verdict is None
    assert result.claim is None
