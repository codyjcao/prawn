from datetime import datetime, timedelta, timezone

from prawn.tools.FetchMessageHistory import (
    MAX_IMAGES,
    MAX_LOOKBACK,
    MAX_MESSAGES,
    FetchMessageHistoryTool,
)
from tests.conftest import FakeMessage, make_channel_with_history


async def test_duration_and_unit_produce_expected_after_cutoff():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    before_call = datetime.now(timezone.utc)
    await tool.execute({"duration": 2, "unit": "hours"})

    _, kwargs = channel.fetch_history.call_args
    expected = before_call - timedelta(hours=2)
    assert abs((kwargs["after"] - expected).total_seconds()) < 5
    assert kwargs["oldest_first"] is True


async def test_lookback_longer_than_max_is_clamped():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    before_call = datetime.now(timezone.utc)
    await tool.execute({"duration": 30, "unit": "days"})

    _, kwargs = channel.fetch_history.call_args
    expected = before_call - MAX_LOOKBACK
    assert abs((kwargs["after"] - expected).total_seconds()) < 5


async def test_limit_is_always_capped_at_max_messages():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    await tool.execute({"duration": 5, "unit": "minutes"})

    _, kwargs = channel.fetch_history.call_args
    assert kwargs["limit"] == MAX_MESSAGES


async def test_bounded_history_is_anchored_before_selected_message():
    channel = make_channel_with_history([])
    selected_at = datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)
    tool = FetchMessageHistoryTool(
        channel=channel,
        before=selected_at,
        max_lookback=timedelta(minutes=15),
        max_messages=10,
    )

    await tool.execute({"duration": 2, "unit": "hours"})

    _, kwargs = channel.fetch_history.call_args
    assert kwargs["before"] == selected_at
    assert kwargs["after"] == selected_at - timedelta(minutes=15)
    assert kwargs["limit"] == 10


async def test_output_is_chronological_and_formatted():
    messages = [
        FakeMessage(
            author="Alice",
            content=FakeMessage.Content("first"),
            timestamp=datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc),
        ),
        FakeMessage(
            author="Bob",
            content=FakeMessage.Content("second"),
            timestamp=datetime(2026, 1, 2, 15, 45, tzinfo=timezone.utc),
        ),
    ]
    channel = make_channel_with_history(messages)
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert result.text == (
        "### Message History\n"
        "2026-01-02 03:04 [Alice] first (image urls: )\n"
        "2026-01-02 15:45 [Bob] second (image urls: )"
    )
    assert result.image_urls == ()


async def test_empty_history_returns_placeholder():
    channel = make_channel_with_history([])
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert result.text == "No message history found in that time window."
    assert result.image_urls == ()


async def test_image_urls_are_collected_across_messages():
    messages = [
        FakeMessage(
            author="Alice",
            content=FakeMessage.Content("a", ("a1.png",)),
        ),
        FakeMessage(
            author="Bob",
            content=FakeMessage.Content("b"),
        ),
        FakeMessage(
            author="Carl",
            content=FakeMessage.Content(
                "c", ("c1.png", "c2.png")
            ),
        ),
    ]
    channel = make_channel_with_history(messages)
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert result.image_urls == ("a1.png", "c1.png", "c2.png")


async def test_image_urls_are_capped_at_max_images():
    messages = [
        FakeMessage(
            author="Alice",
            content=FakeMessage.Content(
                str(i), (f"{i}.png",)
            ),
        )
        for i in range(MAX_IMAGES + 5)
    ]
    channel = make_channel_with_history(messages)
    tool = FetchMessageHistoryTool(channel=channel)

    result = await tool.execute({"duration": 1, "unit": "hours"})

    assert len(result.image_urls) == MAX_IMAGES
