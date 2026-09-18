#!/usr/bin/env python
# -*- coding: utf-8 -*-

import importlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from openai import omit

from prawn.primitives import (
    LanguageModel,
    LanguageModelType,
    OpenAILanguageModel,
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

    await model.invoke(context, output_schema={"type": "object"})

    request = responses.create.await_args.kwargs
    assert request["tools"] is omit
    assert request["text"] is not omit
