import asyncio
import os

from dotenv import load_dotenv

from prawn.primitives import (
    ConcreteLanguageModelPrimitives,
    LanguageModelType
)
from prawn.discord import DiscordEvent
from prawn.discord.DiscordEventSource import DiscordEventSource
from prawn.discord.DiscordEventHandler import DiscordEventHandler
from prawn.managers.EventManager import EventManager


async def main() -> None:
    load_dotenv()
    bot_token = os.environ["DISCORD_BOT_TOKEN"]
    openai_api_key = os.environ["OPENAI_API_KEY"]
    language_model = ConcreteLanguageModelPrimitives(
        openai_api_key
    ).make_language_model(model_type=LanguageModelType.GPT_5_4_MINI)

    handler = DiscordEventHandler(language_model)

    async with DiscordEventSource(bot_token=bot_token) as source:
        manager = EventManager[DiscordEvent](
            handler=handler,
            source=source,
            partition_key=lambda event: event.channel_id,
        )
        await manager.run_events_partitioned()


if __name__ == "__main__":
    asyncio.run(main())
