#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import logging
import os

import discord
from dotenv import load_dotenv

from prawn.primitives import (
    ConcreteLanguageModelPrimitives,
    LanguageModelType
)
from prawn.discord import run_discord_bot
from prawn.tools import create_opgg_client


async def main() -> None:
    load_dotenv()
    discord.utils.setup_logging(
        level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO")),
        root=True,
    )
    bot_token = os.environ["DISCORD_BOT_TOKEN"]
    openai_api_key = os.environ["OPENAI_API_KEY"]
    language_model = ConcreteLanguageModelPrimitives(
        openai_api_key
    ).make_language_model(model_type=LanguageModelType.GPT_5_4)
    opgg_client = create_opgg_client()

    await run_discord_bot(
        language_model=language_model,
        bot_token=bot_token,
        opgg_client=opgg_client,
    )


if __name__ == "__main__":
    asyncio.run(main())
