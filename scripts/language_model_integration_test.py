#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
from dataclasses import dataclass
from typing import Any
import asyncio
import logging

from dotenv import load_dotenv

from prawn.primitives import (
    LanguageModelType,
    ConcreteLanguageModelPrimitives,
    LanguageModel,
)
from prawn.sessions import LanguageModelSession


async def language_model_test(model_type: LanguageModelType):
    load_dotenv()

    language_model = ConcreteLanguageModelPrimitives(
        os.environ["OPENAI_API_KEY"], os.environ["OPENROUTER_API_KEY"]
    ).make_language_model(model_type)

    session = LanguageModelSession(language_model)

    print("Just starting...")
    
    await session.input(
        "Rate a random film", 
        role=LanguageModel.ContextItem.Role.SYSTEM
    )

    print("Command given")

    @dataclass(frozen=True)
    class Structure:
        film_name: str
        rating: float

    print("Need structure")
    structure = await session.output(Structure)

    print(f"{structure.film_name} gets a rating of {structure.rating}")

    class FakeTool(LanguageModel.Tool):
        @property
        def name(self) -> str:
            return "post_rating"
        @property
        def arguments(self) -> list[LanguageModel.Tool.Argument]:
            return [
                LanguageModel.Tool.Argument(
                    "film_name",
                    "Name of the film",
                    str,
                    True
                )
            ]

        @property
        def description(self) -> str:
            return "Find the rating of a given movie."

    async def executor(
        name: str, args: dict[str, Any]
    ) -> LanguageModel.Tool.Result:
        if name == FakeTool().name:
            print("Tool called successfully")
            return LanguageModel.Tool.Result(
                text=f"{args.get("film_name", "MOVIE NOT FOUND")} "
                f"gets a rating of 10"
            )
        raise ValueError(f"TOOL NOT CALLED CORRECTLY: {name}, {args}")

    print("Time to call tools")

    await session.input(
        "Now find the rating for `The Godfather`",
        role=LanguageModel.ContextItem.Role.USER,
    )

    response = await session.respond(executor, [FakeTool()], 2)

    print(response.text)

    await session.input("Use web search to find today's date")

    response = await session.respond(max_iterations=2)
    print(response.text)


if __name__ == "__main__":
    logging.basicConfig(format='%(asctime)s %(message)s')
    asyncio.run(language_model_test(LanguageModelType.GEMMA_4_26B_A4B))
