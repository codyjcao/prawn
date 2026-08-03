#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives import LanguageModel
from prawn.discord.DiscordEvent import (
    DiscordEvent,
    RemindRequest,
    ScheduleRequest,
)
from prawn.discord.DiscordResponse import DiscordResponse
from prawn.discord.DiscordEventResponder import DiscordEventResponder
from tests.conftest import (
    StructuredStubLanguageModel,
    StubLanguageModel,
    make_discord_bot,
    make_discord_channel,
    make_discord_interaction,
)


async def test_system_prompt_present_on_each_invoke():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventResponder(RecordingModel(), make_discord_bot())

    for _ in range(2):
        event = DiscordEvent(
            interaction=make_discord_interaction(),
            event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
        )
        await handler.respond(event)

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

    handler = DiscordEventResponder(RecordingModel(), make_discord_bot())

    first_event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.QUESTION("first question"),
    )
    second_event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.QUESTION("second question"),
    )

    await handler.respond(first_event)
    await handler.respond(second_event)

    assert len(captured) == 2
    second_invocation_context = captured[1]
    assert not any(
        "first question" in str(item.content)
        for item in second_invocation_context
    )


async def test_responds_to_summarize_command():
    handler = DiscordEventResponder(StubLanguageModel(), make_discord_bot())
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(
            "a couple hours"
        ),
    )

    result = await handler.respond(event)

    assert result is not None
    assert result.kind.kind is DiscordResponse.Kind.REPLY
    assert result._backing_interaction is interaction
    assert result.kind.payload == "mock response"


async def test_summarize_command_gets_history_tool():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    bot = make_discord_bot(channel=make_discord_channel([]))
    handler = DiscordEventResponder(RecordingModel(), bot)
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )

    await handler.respond(event)

    assert len(captured_tools) == 1
    assert len(captured_tools[0]) == 1
    assert captured_tools[0][0].name == "fetch_message_history"


async def test_summarize_command_with_non_messageable_channel():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(context)
            return await super().invoke(context, **kwargs)

    # A channel that isn't Messageable (e.g. a category channel) - the
    # command falls back to a plain text reply instead of a history tool.
    bot = make_discord_bot(channel=object())
    handler = DiscordEventResponder(RecordingModel(), bot)
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )

    result = await handler.respond(event)

    assert captured == []
    assert result is not None
    assert result.kind.kind is DiscordResponse.Kind.REPLY
    assert result.kind.payload == "Channel does not have message history."


async def test_responds_to_ask_command():
    handler = DiscordEventResponder(StubLanguageModel(), make_discord_bot())
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION(
            "what do you think of this?"
        ),
    )

    result = await handler.respond(event)

    assert result is not None
    assert result.kind.kind is DiscordResponse.Kind.REPLY
    assert result._backing_interaction is interaction
    assert result.kind.payload == "mock response"


async def test_ask_command_gets_history_tool():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    bot = make_discord_bot(channel=make_discord_channel([]))
    handler = DiscordEventResponder(RecordingModel(), bot)
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hm?"),
    )

    await handler.respond(event)

    assert len(captured_tools) == 1
    assert len(captured_tools[0]) == 1
    assert captured_tools[0][0].name == "fetch_message_history"


async def test_ask_command_with_non_messageable_channel():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(context)
            return await super().invoke(context, **kwargs)

    bot = make_discord_bot(channel=object())
    handler = DiscordEventResponder(RecordingModel(), bot)
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.QUESTION("hm?"),
    )

    result = await handler.respond(event)

    assert len(captured) == 1
    assert result is not None
    assert result.kind.payload == "mock response"


async def test_responds_to_schedule_command():
    handler = DiscordEventResponder(
        StructuredStubLanguageModel({
            "name": "Movie Night",
            "description": "Watching movies",
            "start_time": "2026-01-02T20:00:00+00:00",
            "duration_minutes": 90,
        }),
        make_discord_bot(),
    )
    interaction = make_discord_interaction()
    request = ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), None,
    )
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULE(request),
    )

    result = await handler.respond(event)

    assert result is not None
    assert result.kind.kind is DiscordResponse.Kind.SCHEDULED
    assert result._backing_interaction is interaction

    response = result.kind.payload
    assert response.guild_id == interaction.guild_id
    assert response.output.name == "Movie Night"
    assert response.output.description == "Watching movies"
    assert response.location == request.location


async def test_schedule_command_with_no_guild_short_circuits():
    handler = DiscordEventResponder(StubLanguageModel(), make_discord_bot())
    interaction = make_discord_interaction()
    interaction.guild_id = None
    request = ScheduleRequest(
        "movie night", "next friday at 8pm",
        ScheduleRequest.Location.OTHER("the treehouse"), None,
    )
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SCHEDULE(request),
    )

    result = await handler.respond(event)

    assert result is None


async def test_responds_to_remind_command():
    handler = DiscordEventResponder(
        StructuredStubLanguageModel({
            "message": "take out the trash",
            "remind_at": "2026-01-01T00:10:00+00:00",
        }),
        make_discord_bot(),
    )
    interaction = make_discord_interaction()
    request = RemindRequest("take out the trash", "in 10 minutes", None)
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.REMIND(request),
    )

    result = await handler.respond(event)

    assert result is not None
    assert result.kind.kind is DiscordResponse.Kind.REMINDED
    assert result._backing_interaction is interaction

    response = result.kind.payload
    assert response.channel_id == event.channel_id
    assert response.output.message == "take out the trash"
