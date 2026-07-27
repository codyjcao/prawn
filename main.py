#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import os

from dotenv import load_dotenv

from prawn.primitives import (
    ConcreteLanguageModelPrimitives,
    LanguageModelType
)
from prawn.discord import DiscordEventManager


async def main() -> None:
    load_dotenv()
    bot_token = os.environ["DISCORD_BOT_TOKEN"]
    openai_api_key = os.environ["OPENAI_API_KEY"]
    language_model = ConcreteLanguageModelPrimitives(
        openai_api_key
    ).make_language_model(model_type=LanguageModelType.GPT_5_4)

    manager = DiscordEventManager(
        language_model=language_model,
        bot_token=bot_token,
    )
    await manager.run_events()


if __name__ == "__main__":
    asyncio.run(main())
