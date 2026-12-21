#!/usr/bin/env python
# -*- coding: utf-8 -*-

import importlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from openai import omit
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)

from prawn.primitives import (
    LanguageModel,
    LanguageModelType,
    OpenAILanguageModel,
)
from prawn.primitives.language_models.OpenAILanguageModel import (
    OpenAIContextItem,
)


@pytest.mark.asyncio
async def test_gemma_omits_tools_for_structured_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = SimpleNamespace(
        create=AsyncMock(
            return_value=SimpleNamespace(output=[], id="response-id")
        )
    )
    module = importlib.import_module(
        "prawn.primitives.language_models.OpenAILanguageModel"
    )
    monkeypatch.setattr(
        module,
        "AsyncOpenAI",
        lambda **_kwargs: SimpleNamespace(responses=responses),
    )
    model = OpenAILanguageModel(
        LanguageModelType.GEMMA_4_26B_A4B,
        "openrouter-key",
    )
    context = [
        model.make_context_item(
            LanguageModel.ContextItem.Role.USER,
            LanguageModel.ContextItem.Content.TEXT("Answer as JSON"),
        )
    ]

    _, response_token = await model.invoke(
        context,
        output_schema={"type": "object"},
    )

    request = responses.create.await_args.kwargs
    assert "previous_response_id" not in request
    assert request["text"] is not omit
    assert request["tools"] is omit
    assert response_token is None


@pytest.mark.asyncio
async def test_gemma_skips_openrouter_web_search_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The OpenAI SDK can decode this OpenRouter event as a message without content.
    search_event = ResponseOutputMessage.model_construct(
        id="search-id",
        status="completed",
        type="openrouter:web_search",
        action={"type": "search", "query": "Today's date"},
    )
    answer = ResponseOutputMessage(
        id="message-id",
        role="assistant",
        status="completed",
        type="message",
        content=[
            ResponseOutputText(
                type="output_text", text="Today is Monday.", annotations=[]
            )
        ],
    )
    responses = SimpleNamespace(
        create=AsyncMock(return_value=SimpleNamespace(output=[search_event, answer]))
    )
    module = importlib.import_module(
        "prawn.primitives.language_models.OpenAILanguageModel"
    )
    monkeypatch.setattr(
        module,
        "AsyncOpenAI",
        lambda **_kwargs: SimpleNamespace(responses=responses),
    )
    model = OpenAILanguageModel(LanguageModelType.GEMMA_4_26B_A4B, "openrouter-key")
    context = [
        model.make_context_item(
            LanguageModel.ContextItem.Role.USER,
            LanguageModel.ContextItem.Content.TEXT("Use web search to find today's date"),
        )
    ]

    items, _ = await model.invoke(context)

    assert len(items) == 1
    assert items[0].content.payload == "Today is Monday."


@pytest.mark.asyncio
async def test_response_message_exposes_url_citations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer = ResponseOutputMessage(
        id="message-id",
        role="assistant",
        status="completed",
        type="message",
        content=[
            ResponseOutputText.model_construct(
                type="output_text",
                text="The answer.",
                annotations=[
                    SimpleNamespace(
                        type="url_citation",
                        url="https://example.com/source",
                        title="Example source",
                        start_index=0,
                        end_index=0,
                    )
                ],
            )
        ],
    )
    responses = SimpleNamespace(
        create=AsyncMock(return_value=SimpleNamespace(output=[answer]))
    )
    module = importlib.import_module(
        "prawn.primitives.language_models.OpenAILanguageModel"
    )
    monkeypatch.setattr(
        module,
        "AsyncOpenAI",
        lambda **_kwargs: SimpleNamespace(responses=responses),
    )
    model = OpenAILanguageModel(
        LanguageModelType.GEMMA_4_26B_A4B, "openrouter-key"
    )
    context = [
        model.make_context_item(
            LanguageModel.ContextItem.Role.USER,
            LanguageModel.ContextItem.Content.TEXT("Find the source."),
        )
    ]

    items, _ = await model.invoke(context)

    assert items[0].citations == (
        LanguageModel.Citation(
            url="https://example.com/source",
            title="Example source",
        ),
    )


@pytest.mark.asyncio
async def test_openai_uses_previous_response_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = SimpleNamespace(
        create=AsyncMock(
            return_value=SimpleNamespace(output=[], id="response-id")
        )
    )
    module = importlib.import_module(
        "prawn.primitives.language_models.OpenAILanguageModel"
    )
    monkeypatch.setattr(
        module,
        "AsyncOpenAI",
        lambda **_kwargs: SimpleNamespace(responses=responses),
    )
    model = OpenAILanguageModel(
        LanguageModelType.GPT_5_4,
        "openai-key",
        enable_web_search=False,
    )
    context = [
        model.make_context_item(
            LanguageModel.ContextItem.Role.USER,
            LanguageModel.ContextItem.Content.TEXT("Hello"),
        )
    ]

    _, response_token = await model.invoke(context)
    await model.invoke(context, last_response_token=response_token)

    assert response_token is not None
    request = responses.create.await_args.kwargs
    assert request["previous_response_id"] == "response-id"


def test_tool_call_replay_omits_null_optional_fields() -> None:
    tool_call = ResponseFunctionToolCall(
        type="function_call",
        call_id="call-id",
        name="lookup",
        arguments="{}",
    )
    item = OpenAIContextItem(
        LanguageModel.ContextItem.Role.ASSISTANT,
        OpenAIContextItem.BackingItem.TOOL_CALL(tool_call),
    )

    assert item._dictionary_representation() == {
        "arguments": "{}",
        "call_id": "call-id",
        "name": "lookup",
        "type": "function_call",
    }
