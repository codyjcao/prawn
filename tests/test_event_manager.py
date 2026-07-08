from unittest.mock import AsyncMock, MagicMock

from prawn.managers.EventManager import EventManager
from prawn.discord import DiscordEvent, DiscordOutboundPayload
from tests.conftest import make_discord_message


def make_inbound():
    return DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message())
    )


def make_outbound():
    return DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_SEND(
            DiscordOutboundPayload(channel_id="111", text="response")
        )
    )


async def test_handle_event_returns_handler_response():
    outbound = make_outbound()
    handler = MagicMock()
    handler.handle = AsyncMock(return_value=outbound)
    manager = EventManager(handler=handler, source=MagicMock())

    result = await manager.handle_event(make_inbound())
    assert result is outbound


async def test_run_events_forwards_response_to_source():
    outbound = make_outbound()
    handler = MagicMock()
    handler.handle = AsyncMock(return_value=outbound)

    source = MagicMock()
    source.send_outbound_event = AsyncMock()
    source.events = lambda: _one_event(make_inbound())

    await EventManager(handler=handler, source=source).run_events()

    source.send_outbound_event.assert_called_once_with(outbound)


async def test_run_events_skips_none_response():
    handler = MagicMock()
    handler.handle = AsyncMock(return_value=None)

    source = MagicMock()
    source.send_outbound_event = AsyncMock()
    source.events = lambda: _one_event(make_inbound())

    await EventManager(handler=handler, source=source).run_events()

    source.send_outbound_event.assert_not_called()


async def _one_event(event):
    yield event
