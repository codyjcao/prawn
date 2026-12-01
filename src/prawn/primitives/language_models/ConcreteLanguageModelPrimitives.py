#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import assert_never

from prawn.primitives.language_models.LanguageModelPrimitives import (
    LanguageModel,
    LanguageModelType,
)
from prawn.primitives.language_models.OpenAILanguageModel import (
    OpenAILanguageModel
)
from prawn.primitives.language_models.CLILanguageModel import CLILanguageModel


class ConcreteLanguageModelPrimitives:
    def __init__(
        self,
        openai_api_key: str | None = None,
        openrouter_api_key: str | None = None,
    ) -> None:
        self._openai_api_key = openai_api_key
        self._openrouter_api_key = openrouter_api_key

    def make_language_model(
        self, model_type: LanguageModelType
    ) -> LanguageModel:
        match model_type:
            case LanguageModelType.CLI:
                return CLILanguageModel()
            case LanguageModelType.GPT_5_4 | LanguageModelType.GPT_5_4_MINI:
                api_key = self._openai_api_key
                provider_name = "OpenAI"
            case LanguageModelType.GEMMA_4_26B_A4B:
                api_key = self._openrouter_api_key
                provider_name = "OpenRouter"
            case _ as unreachable:
                assert_never(unreachable)

        if api_key is None:
            raise ValueError(
                f"{model_type} requires an {provider_name} API key"
            )
        return OpenAILanguageModel(model_type, api_key)
