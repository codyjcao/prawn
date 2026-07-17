from prawn.primitives import LanguageModel
from prawn.discord.DiscordEvent import (
    AskCommandInvocation,
    DiscordEvent,
    SummarizeCommandInvocation,
)
from prawn.discord.DiscordEventHandler import DiscordEventHandler
from tests.conftest import (
    StubLanguageModel,
    make_channel_with_history,
    make_discord_interaction,
)


async def test_system_prompt_present_on_each_invoke():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    channel = make_channel_with_history([])

    for _ in range(2):
        event = DiscordEvent(
            DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
                SummarizeCommandInvocation(
                    interaction=make_discord_interaction(channel=channel),
                    content=SummarizeCommandInvocation.Content(
                        timeframe=None
                    ),
                )
            )
        )
        await handler.handle(event)

    assert len(captured) == 2
    for context in captured:
        system_items = [
            item for item in context
            if item.role == LanguageModel.ContextItem.Role.SYSTEM
        ]
        assert len(system_items) >= 1


async def test_sessions_are_not_shared_across_invocations():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    channel = make_channel_with_history([])

    first_event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=make_discord_interaction(channel=channel),
                content=AskCommandInvocation.Content(
                    question="first question"
                ),
            )
        )
    )
    second_event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=make_discord_interaction(channel=channel),
                content=AskCommandInvocation.Content(
                    question="second question"
                ),
            )
        )
    )

    await handler.handle(first_event)
    await handler.handle(second_event)

    assert len(captured) == 2
    second_invocation_context = captured[1]
    assert not any(
        "first question" in str(item.content)
        for item in second_invocation_context
    )


async def test_responds_to_summarize_command():
    handler = DiscordEventHandler(StubLanguageModel())
    channel = make_channel_with_history([])
    interaction = make_discord_interaction(channel=channel)
    event = DiscordEvent(
        DiscordEvent.BackingItem.SUMMARIZE_COMMAND(
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(
                    timeframe="a couple hours"
                ),
            )
        )
    )

    result = await handler.handle(event)

    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert result.data.content.item.text == "mock response"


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
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(timeframe=None),
            )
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
            SummarizeCommandInvocation(
                interaction=interaction,
                content=SummarizeCommandInvocation.Content(timeframe=None),
            )
        )
    )

    result = await handler.handle(event)

    assert captured == []
    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert "history" in result.data.content.item.text.lower()


async def test_responds_to_ask_command():
    handler = DiscordEventHandler(StubLanguageModel())
    channel = make_channel_with_history([])
    interaction = make_discord_interaction(channel=channel)
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(
                    question="what do you think of this?"
                ),
            )
        )
    )

    result = await handler.handle(event)

    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert result.data.content.item.text == "mock response"


async def test_ask_command_gets_history_tool():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    channel = make_channel_with_history([])
    interaction = make_discord_interaction(channel=channel)
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(question="hm?"),
            )
        )
    )

    await handler.handle(event)

    assert len(captured_tools) == 1
    assert len(captured_tools[0]) == 1
    assert captured_tools[0][0].name == "fetch_message_history"


async def test_ask_command_with_no_channel_short_circuits():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(context)
            return await super().invoke(context, **kwargs)

    handler = DiscordEventHandler(RecordingModel())
    interaction = make_discord_interaction(channel=None)
    event = DiscordEvent(
        DiscordEvent.BackingItem.ASK_COMMAND(
            AskCommandInvocation(
                interaction=interaction,
                content=AskCommandInvocation.Content(question="hm?"),
            )
        )
    )

    result = await handler.handle(event)

    assert captured == []
    assert result is not None
    assert result.type == "INTERACTION_REPLY"
    assert result._backing_item.item.interaction is interaction
    assert "history" in result.data.content.item.text.lower()
