from datetime import datetime, timedelta, timezone

from prawn.discord.tools.FetchMessageHistory import (
    MAX_LOOKBACK,
    MAX_MESSAGES,
    FetchMessageHistoryTool,
)
from tests.conftest import make_channel_with_history, make_discord_message


async def test_duration_and_unit_produce_expected_after_cutoff():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    before_call = datetime.now(timezone.utc)
    await tool.execute({"duration": 2, "unit": "hours"})

    _, kwargs = channel.history.call_args
    expected = before_call - timedelta(hours=2)
    assert abs((kwargs["after"] - expected).total_seconds()) < 5
    assert kwargs["oldest_first"] is True


async def test_lookback_longer_than_max_is_clamped():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    before_call = datetime.now(timezone.utc)
    await tool.execute({"duration": 30, "unit": "days"})

    _, kwargs = channel.history.call_args
    expected = before_call - MAX_LOOKBACK
    assert abs((kwargs["after"] - expected).total_seconds()) < 5


async def test_limit_is_always_capped_at_max_messages():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    await tool.execute({"duration": 5, "unit": "minutes"})

    _, kwargs = channel.history.call_args
    assert kwargs["limit"] == MAX_MESSAGES


async def test_output_is_chronological_and_formatted():
    messages = [
        make_discord_message(
            content="first", author_id=1, author_name="Alice"
        ),
        make_discord_message(content="second", author_id=2, author_name="Bob"),
    ]
    channel = make_channel_with_history(messages)
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert result == "[Alice] first\n[Bob] second"


async def test_bot_authored_messages_are_included():
    messages = [
        make_discord_message(content="human", author_name="Alice"),
        make_discord_message(content="bot reply", author_name="Bot", is_bot=True),
    ]
    channel = make_channel_with_history(messages)
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert result == "[Alice] human\n[Bot] bot reply"


async def test_empty_history_returns_placeholder():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert result == "No message history found in that time window."
