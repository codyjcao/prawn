#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = (
    "Critique",
    "GeneratorCriticWorkflow",
    "WorkflowExhaustedError",
)

from collections.abc import Callable
from typing import Any, cast

from pydantic import BaseModel

from prawn.sessions import LanguageModelSession

from .AbstractAgenticWorkflow import AbstractAgenticWorkflow


class Critique(BaseModel):
    approved: bool
    feedback: str = ""


class WorkflowExhaustedError(RuntimeError):
    def __init__(
        self,
        attempts: int,
        candidate: Any,
        critique: Critique,
    ):
        self.attempts = attempts
        self.candidate = candidate
        self.critique = critique
        super().__init__(
            f"Generator-critic workflow exhausted after {attempts} "
            "attempts without approval"
        )


class GeneratorCriticWorkflow[Input, Output](
    AbstractAgenticWorkflow[Input, Output]
):
    def __init__(
        self,
        generator: LanguageModelSession.Factory,
        critic: LanguageModelSession.Factory,
        generation_prompt: str,
        critic_prompt: str,
        output_type: type[Output] | None = None,
        max_attempts: int = 3,
        input_formatter: Callable[[Input], str] | None = None,
        output_formatter: Callable[[Output], str] | None = None,
    ):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")

        self.__generator_factory = generator
        self.__critic_factory = critic
        self.__generation_prompt = generation_prompt
        self.__critic_prompt = critic_prompt
        self.__output_type = cast(type[Output], output_type or str)
        self.__max_attempts = max_attempts
        self.__input_formatter = input_formatter or self.__format_value
        self.__output_formatter = output_formatter or self.__format_value

    async def respond(self, input: Input) -> Output:
        formatted_input = self.__input_formatter(input)
        generator = self.__generator_factory()

        candidate: Output | None = None
        critique: Critique | None = None

        for attempt in range(1, self.__max_attempts + 1):
            if attempt == 1:
                await generator.input(
                    self.__generation_prompt,
                    f"Input:\n{formatted_input}",
                )
            else:
                assert critique is not None
                await generator.input(
                    "The previous candidate was rejected. Generate a "
                    "corrected candidate using this feedback:\n"
                    f"{critique.feedback}",
                )

            candidate = await generator.output(self.__output_type)

            critic = self.__critic_factory()
            await critic.input(
                self.__critic_prompt,
                f"Input:\n{formatted_input}",
                "Candidate:\n"
                f"{self.__output_formatter(candidate)}",
            )
            critique = await critic.output(Critique)

            if critique.approved:
                return candidate

        assert candidate is not None
        assert critique is not None
        raise WorkflowExhaustedError(
            attempts=self.__max_attempts,
            candidate=candidate,
            critique=critique,
        )

    @staticmethod
    def __format_value(value: Any) -> str:
        if isinstance(value, BaseModel):
            return value.model_dump_json()
        return str(value)
