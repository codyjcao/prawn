#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives import LanguageModel
from prawn.discord.DiscordEvent import (
    DiscordEvent,
    DiscordOutboundPayload,
    ResearchCommandInvocation,
    SummarizeCommandInvocation,
)
from prawn.discord.DiscordEventHandler import DiscordEventHandler
from tests.conftest import (
    StubLanguageModel,
    make_channel_with_history,
    make_discord_interaction,
    make_discord_message,
)


async def test_ignores_message_send():
    handler = DiscordEventHandler(StubLanguageModel())
    event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_SEND(
            DiscordOutboundPayload(channel_id=111, text="hi")
        )
    )
    assert await handler.handle(event) is None


async def test_responds_to_message_create():
    handler = DiscordEventHandler(StubLanguageModel())
    event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message())
    )

    result = await handler.handle(event)

    assert result is not None
    assert result.type == "MESSAGE_SEND"
    assert result.channel_id == 111
    assert result.data.content.item == "mock response"


async def test_reply_targets_original_message():
    handler = DiscordEventHandler(StubLanguageModel())
    event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message())
    )

    result = await handler.handle(event)

    payload = result._backing_item.item
    assert payload.reply_to_message_id == event._backing_item.item.id


async def test_system_prompt_in_context_on_first_invoke():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message())
    )
    await handler.handle(event)

    assert len(captured) == 1
    system_items = [
        item for item in captured[0]
        if item.role == LanguageModel.ContextItem.Role.SYSTEM
    ]
    assert len(system_items) >= 1


async def test_sessions_are_isolated_per_channel():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())

    first_event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(
            make_discord_message(
                content="!prawn from channel one", channel_id=111
            )
        )
    )
    second_event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(
            make_discord_message(
                content="!prawn from channel two", channel_id=222
            )
        )
    )

    await handler.handle(first_event)
    await handler.handle(second_event)

    assert len(captured) == 2
    second_channel_context = captured[1]
    assert not any(
        item.content == LanguageModel.ContextItem.Content.TEXT(
            "[Codes] !prawn from channel one"
        )
        for item in second_channel_context
    )


async def test_responds_to_research_command():
    handler = DiscordEventHandler(StubLanguageModel())
    interaction = make_discord_interaction()
    event = DiscordEvent(
        DiscordEvent.BackingItem.RESEARCH_COMMAND(
            ResearchCommandInvocation(interaction=interaction, query="shrimp")
        )
    )

    result = await handler.handle(event)

    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert result.data.content.item == "mock response"


async def test_research_command_gets_tool_but_message_create_does_not():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    handler = DiscordEventHandler(RecordingModel())

    message_event = DiscordEvent(
        DiscordEvent.BackingItem.MESSAGE_CREATE(make_discord_message())
    )
    research_event = DiscordEvent(
        DiscordEvent.BackingItem.RESEARCH_COMMAND(
            ResearchCommandInvocation(
                interaction=make_discord_interaction(), query="shrimp"
            )
        )
    )

    await handler.handle(message_event)
    await handler.handle(research_event)

    assert captured_tools[0] is None
    assert captured_tools[1] is not None
    assert len(captured_tools[1]) == 1
    assert captured_tools[1][0].name == "note_research_finding"


async def test_responds_to_summarize_command():
    handler = DiscordEventHandler(StubLanguageModel())
    channel = make_channel_with_history([])
    interaction = make_discord_interaction(channel=channel)
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction, timeframe="a couple hours"
            )
        )
    )

    result = await handler.handle(event)

    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert result.data.content.item == "mock response"


async def test_summarize_command_gets_history_tool():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    channel = make_channel_with_history([])
    interaction = make_discord_interaction(channel=channel)
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(interaction=interaction, timeframe=None)
        )
    )

    await handler.handle(event)

    assert len(captured_tools) == 1
    assert len(captured_tools[0]) == 1
    assert captured_tools[0][0].name == "fetch_message_history"


async def test_summarize_command_with_no_channel_short_circuits():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(context)
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    interaction = make_discord_interaction(channel=None)
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(interaction=interaction, timeframe=None)
        )
    )

    result = await handler.handle(event)

    assert captured == []
    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert "history" in result.data.content.item.lower()
