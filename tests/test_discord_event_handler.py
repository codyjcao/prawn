from prawn.primitives import LanguageModel
from prawn.discord.DiscordEvent import DiscordEvent, DiscordOutboundPayload
from prawn.discord.DiscordEventHandler import DiscordEventHandler
from tests.conftest import StubLanguageModel, make_discord_message


async def test_ignores_message_send():
    handler = DiscordEventHandler(StubLanguageModel())
    event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_SEND(
            DiscordOutboundPayload(channel_id="111", text="hi")
        )
    )
    assert await handler.handle(event) is None


async def test_responds_to_message_create():
    handler = DiscordEventHandler(StubLanguageModel())
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message()))

    result = await handler.handle(event)

    assert result is not None
    assert result.kind == "MESSAGE_SEND"
    assert result.data.channel_id == "111"
    assert result.data.text == "mock response"


async def test_reply_targets_original_message():
    handler = DiscordEventHandler(StubLanguageModel())
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message()))

    result = await handler.handle(event)

    payload = result._backing_item.item
    assert payload.reply_to_message_id == event.id


async def test_system_prompt_in_context_on_first_invoke():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    event = DiscordEvent(DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message()))
    await handler.handle(event)

    assert len(captured) == 1
    system_items = [
        item for item in captured[0]
        if item.role == LanguageModel.ContextItem.Role.SYSTEM
    ]
    assert len(system_items) >= 1
