#!/usr/bin/env python
# -*- coding: utf-8 -*-

import uuid
from datetime import timedelta

from prawn.primitives import LanguageModel
from prawn.discord.DiscordEvent import (
    AskMode,
    AskRequest,
    DiscordEvent,
    LFGPostedPayload,
    LFGReactionPayload,
    LFGRequest,
    LFGTimeoutPayload,
    RemindDeliverPayload,
    RemindRequest,
    ScheduleRequest,
)
from prawn.discord.DiscordResponse import DiscordResponse, LFGInviteResponse
from prawn.discord.responders.DiscordEventResponder import (
    DiscordEventResponder,
    DEFAULT_LFG_TIMEOUT_DURATION,
    MAX_LFG_TIMEOUT_DURATION,
)
from tests.conftest import (
    StructuredStubLanguageModel,
    StubLanguageModel,
    make_discord_bot,
    make_discord_channel,
    make_discord_interaction,
    make_league_tool_map,
    make_valorant_tool_map,
)


async def test_system_prompt_present_on_each_invoke():
    captured = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, **kwargs):
            captured.append(list(context))
            return await super().invoke(context, **kwargs)

    handler = DiscordEventResponder(
        RecordingModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )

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

    handler = DiscordEventResponder(
        RecordingModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )

    first_event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("first question", AskMode.GENERAL)
        ),
    )
    second_event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("second question", AskMode.GENERAL)
        ),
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
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(
            "a couple hours"
        ),
    )

    result = await handler.respond(event)
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.REPLY
    assert response._backing_interaction is interaction
    assert response.type.payload == "mock response"


async def test_summarize_command_gets_history_tool():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    bot = make_discord_bot(channel=make_discord_channel([]))
    handler = DiscordEventResponder(
        RecordingModel(), make_league_tool_map(), make_valorant_tool_map(), bot
    )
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
    handler = DiscordEventResponder(
        RecordingModel(), make_league_tool_map(), make_valorant_tool_map(), bot
    )
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.SUMMARIZE_TIMEFRAME(None),
    )

    result = await handler.respond(event)
    response = result.response

    assert captured == []
    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.REPLY
    assert response.type.payload == "Channel does not have message history."


async def test_responds_to_ask_command():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("what do you think of this?", AskMode.GENERAL)
        ),
    )

    result = await handler.respond(event)
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.REPLY
    assert response._backing_interaction is interaction
    assert response.type.payload == "mock response"


async def test_ask_command_gets_history_tool():
    captured_tools = []

    class RecordingModel(StubLanguageModel):
        async def invoke(self, context, tools=None, **kwargs):
            captured_tools.append(tools)
            return await super().invoke(context, tools=tools, **kwargs)

    bot = make_discord_bot(channel=make_discord_channel([]))
    handler = DiscordEventResponder(
        RecordingModel(), make_league_tool_map(), make_valorant_tool_map(), bot
    )
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hm?", AskMode.GENERAL)
        ),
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
    handler = DiscordEventResponder(
        RecordingModel(), make_league_tool_map(), make_valorant_tool_map(), bot
    )
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("hm?", AskMode.GENERAL)
        ),
    )

    result = await handler.respond(event)
    response = result.response

    assert len(captured) == 1
    assert response is not None
    assert response.type.payload == "mock response"


async def test_ask_modes_only_enable_their_relevant_tools_and_prompt():
    cases = (
        (AskMode.LEAGUE_OF_LEGENDS, "lol_test_tool", "League of Legends"),
        (AskMode.VALORANT, "valorant_test_tool", "Valorant"),
    )

    for mode, expected_tool, expected_prompt in cases:
        captured_context = []
        captured_tools = []

        class RecordingModel(StubLanguageModel):
            async def invoke(self, context, tools=None, **kwargs):
                captured_context.append(list(context))
                captured_tools.append(tools)
                return await super().invoke(context, tools=tools, **kwargs)

        handler = DiscordEventResponder(
            RecordingModel(),
            make_league_tool_map(),
            make_valorant_tool_map(),
            make_discord_bot(),
        )
        event = DiscordEvent(
            interaction=make_discord_interaction(),
            event_type=DiscordEvent.EventType.ASK(
                AskRequest("what should I play?", mode)
            ),
        )

        await handler.respond(event)

        tool_names = {tool.name for tool in captured_tools[0]}
        assert tool_names == {expected_tool, "fetch_message_history"}

        text_items = [
            item.content.payload
            for item in captured_context[0]
            if item.content.kind is LanguageModel.ContextItem.Content.TEXT
        ]
        assert any(expected_prompt in text for text in text_items)
        assert any(
            "[Codes (222)] what should I play?" in text
            for text in text_items
        )


async def test_game_ask_routes_calls_to_selected_tool_map():
    league_tools = make_league_tool_map()
    valorant_tools = make_valorant_tool_map()

    class ToolCallingModel(StubLanguageModel):
        def __init__(self):
            self.invocations = 0

        async def invoke(self, context, **kwargs):
            self.invocations += 1
            if self.invocations == 1:
                return [self.make_context_item(
                    role=LanguageModel.ContextItem.Role.ASSISTANT,
                    content=LanguageModel.ContextItem.Content.TOOL_CALL(
                        ("call-1", "lol_test_tool", {})
                    ),
                )], None
            return await super().invoke(context, **kwargs)

    handler = DiscordEventResponder(
        ToolCallingModel(), league_tools, valorant_tools, make_discord_bot()
    )
    event = DiscordEvent(
        interaction=make_discord_interaction(),
        event_type=DiscordEvent.EventType.ASK(
            AskRequest("analyze this matchup", AskMode.LEAGUE_OF_LEGENDS)
        ),
    )

    result = await handler.respond(event)

    assert result.response is not None
    assert league_tools.calls == [("lol_test_tool", {})]
    assert valorant_tools.calls == []


async def test_responds_to_schedule_command():
    handler = DiscordEventResponder(
        StructuredStubLanguageModel({
            "name": "Movie Night",
            "description": "Watching movies",
            "start_time": "2026-01-02T20:00:00+00:00",
            "duration_minutes": 90,
        }),
        make_league_tool_map(),
        make_valorant_tool_map(),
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
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.SCHEDULED
    assert response._backing_interaction is interaction

    payload = response.type.payload
    assert payload.guild_id == interaction.guild_id
    assert payload.output.name == "Movie Night"
    assert payload.output.description == "Watching movies"
    assert payload.location == request.location


async def test_schedule_command_with_no_guild_short_circuits():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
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

    assert result.response is None
    assert result.schedule == ()


async def test_responds_to_remind_command():
    handler = DiscordEventResponder(
        StructuredStubLanguageModel({
            "message": "take out the trash",
            "remind_at": "2026-01-01T00:10:00+00:00",
        }),
        make_league_tool_map(),
        make_valorant_tool_map(),
        make_discord_bot(),
    )
    interaction = make_discord_interaction()
    request = RemindRequest("take out the trash", "in 10 minutes", None)
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.REMIND(request),
    )

    result = await handler.respond(event)
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.REMIND_ACK
    assert response._backing_interaction is interaction
    ack = response.type.payload
    assert ack.message == "take out the trash"

    assert len(result.schedule) == 1
    scheduled = result.schedule[0]
    assert isinstance(scheduled.key, uuid.UUID)
    assert scheduled.event.type.kind is DiscordEvent.EventType.REMIND_DELIVER
    assert scheduled.event.type.payload.channel_id == event.channel_id
    assert scheduled.event.type.payload.message == "take out the trash"


async def test_remind_deliver_produces_channel_message():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    event = DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.REMIND_DELIVER(
            RemindDeliverPayload(555, "take out the trash")
        ),
    )

    result = await handler.respond(event)
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.REMIND_MESSAGE
    assert response._backing_interaction is None
    assert response.type.payload.channel_id == 555
    assert response.type.payload.message == "take out the trash"


async def test_responds_to_lfg_command():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    interaction = make_discord_interaction()
    event = DiscordEvent(
        interaction=interaction,
        event_type=DiscordEvent.EventType.LFG(
            LFGRequest("Valorant", 2, "ranked only", 15)
        ),
    )

    result = await handler.respond(event)
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.LFG_INVITE
    assert response._backing_interaction is interaction
    assert response.type.payload == LFGInviteResponse(
        "Valorant", 2, "ranked only", 15
    )
    assert result.schedule == ()


async def test_lfg_posted_schedules_timeout_with_default_wait_minutes():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    event = DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_POSTED(
            LFGPostedPayload(999, "Valorant", 2, None, None)
        ),
    )

    result = await handler.respond(event)

    assert result.response is None
    assert len(result.schedule) == 1
    scheduled = result.schedule[0]
    assert scheduled.key == 999
    assert scheduled.delay == DEFAULT_LFG_TIMEOUT_DURATION
    assert scheduled.event.type.kind is DiscordEvent.EventType.LFG_TIMEOUT
    assert scheduled.event.type.payload.message_id == 999


async def test_lfg_posted_uses_requested_wait_minutes():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    event = DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_POSTED(
            LFGPostedPayload(999, "Valorant", 2, None, 10)
        ),
    )

    result = await handler.respond(event)

    scheduled = result.schedule[0]
    assert scheduled.delay == timedelta(minutes=10)


async def test_lfg_posted_clamps_wait_minutes_to_max():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    event = DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_POSTED(
            LFGPostedPayload(999, "Valorant", 2, None, 500)
        ),
    )

    result = await handler.respond(event)

    scheduled = result.schedule[0]
    assert scheduled.delay == MAX_LFG_TIMEOUT_DURATION


async def test_lfg_reaction_below_threshold_produces_no_response():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_POSTED(
            LFGPostedPayload(999, "Valorant", 2, None, None)
        ),
    ))

    result = await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_REACTION(
            LFGReactionPayload(999, 111)
        ),
    ))

    assert result.response is None
    assert result.cancel == ()


async def test_lfg_reaction_at_threshold_completes_party():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_POSTED(
            LFGPostedPayload(999, "Valorant", 2, None, None)
        ),
    ))
    await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_REACTION(
            LFGReactionPayload(999, 111)
        ),
    ))

    result = await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_REACTION(
            LFGReactionPayload(999, 222)
        ),
    ))
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.LFG_READY
    assert response.type.payload.channel_id == 555
    assert "<@111>" in response.type.payload.message
    assert "<@222>" in response.type.payload.message
    assert result.cancel == (999,)


async def test_lfg_reaction_on_untracked_message_is_noop():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )

    result = await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_REACTION(
            LFGReactionPayload(999, 111)
        ),
    ))

    assert result.response is None
    assert result.cancel == ()


async def test_lfg_timeout_on_tracked_message_announces_and_clears_state():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )
    await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_POSTED(
            LFGPostedPayload(999, "Valorant", 2, None, None)
        ),
    ))
    await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_REACTION(
            LFGReactionPayload(999, 111)
        ),
    ))

    result = await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_TIMEOUT(
            LFGTimeoutPayload(999)
        ),
    ))
    response = result.response

    assert response is not None
    assert response.type.kind is DiscordResponse.ResponseType.LFG_TIMEOUT
    assert response.type.payload.channel_id == 555
    assert "<@111>" in response.type.payload.message
    assert result.schedule == ()

    # a reaction arriving after the timeout should now be untracked
    late_reaction = await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_REACTION(
            LFGReactionPayload(999, 111)
        ),
    ))
    assert late_reaction.response is None


async def test_lfg_timeout_on_untracked_message_is_noop():
    handler = DiscordEventResponder(
        StubLanguageModel(), make_league_tool_map(), make_valorant_tool_map(),
        make_discord_bot()
    )

    result = await handler.respond(DiscordEvent(
        channel_id=555,
        event_type=DiscordEvent.EventType.LFG_TIMEOUT(
            LFGTimeoutPayload(999)
        ),
    ))

    assert result.response is None
