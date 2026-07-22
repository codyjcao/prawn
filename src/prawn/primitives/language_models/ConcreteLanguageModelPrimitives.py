#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives.language_models.LanguageModelPrimitives import (
    LanguageModel,
    LanguageModelType,
)
from prawn.primitives.language_models.OpenAILanguageModel import (
    OpenAILanguageModel
)
from prawn.primitives.language_models.CLILanguageModel import CLILanguageModel


class ConcreteLanguageModelPrimitives:
    def __init__(self, openai_api_key: str | None = None) -> None:
        self._openai_api_key = openai_api_key

    def make_language_model(
        self, model_type: LanguageModelType
    ) -> LanguageModel:
        match model_type:
            case LanguageModelType.CLI:
                return CLILanguageModel()
            case LanguageModelType.GPT_5_4 | LanguageModelType.GPT_5_4_MINI:
                if self._openai_api_key is None:
                    raise ValueError(
                        f"{model_type} requires an OpenAI API key"
                    )
                return OpenAILanguageModel(model_type, self._openai_api_key)
            case _:
                raise ValueError(f"Unsupported model type: {model_type}")
