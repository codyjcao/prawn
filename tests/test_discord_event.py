from prawn.discord.DiscordEvent import DiscordEvent, DiscordOutboundPayload
from tests.conftest import make_discord_message


def test_message_create_kind():
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message()))
    assert event.kind == "MESSAGE_CREATE"


def test_message_create_data():
    msg = make_discord_message(content="!ping")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(msg))
    data = event.data
    assert data.text == "!ping"
    assert data.channel_id == "111"
    assert data.channel_name == "general"
    assert data.author_id == "222"
    assert data.author_name == "Codes"
    assert data.guild_id == "333"
    assert data.attachment_urls == []


def test_message_create_id():
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message()))
    assert event.id == "123456789"


def test_message_create_no_guild():
    msg = make_discord_message(guild_id=None)
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(msg))
    assert event.data.guild_id is None


def test_message_send_kind():
    payload = DiscordOutboundPayload(channel_id="111", text="hello")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_SEND(payload))
    assert event.kind == "MESSAGE_SEND"


def test_message_send_data():
    payload = DiscordOutboundPayload(channel_id="111", text="hello")
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_SEND(payload))
    data = event.data
    assert data.text == "hello"
    assert data.channel_id == "111"
    assert data.channel_name is None
    assert data.author_id is None
    assert data.author_name is None
    assert data.attachment_urls == []
