#!/usr/bin/env python
# -*- coding: utf-8 -*-

from discord.abc import Messageable

from prawn.primitives import LanguageModel, EventHandler
from prawn.sessions import LanguageModelSession


from .commands import (
    handle_ask_command,
    handle_summarize_command,
    handle_schedule_command,
)
from .DiscordEvent import DiscordEvent
from .DiscordHistoricalMessageChannel import DiscordHistoricalMessageChannel

class DiscordEventHandler(EventHandler[DiscordEvent]):
    def __init__(self, language_model: LanguageModel):
        self.__language_model = language_model

    def __new_session(self) -> LanguageModelSession:
        system_context_item = self.__language_model.make_context_item(
            role=LanguageModel.ContextItem.Role.SYSTEM,
            content=LanguageModel.ContextItem.Content.TEXT(SYSTEM_PROMPT)
        )
        return LanguageModelSession(
            language_model=self.__language_model,
            context=[system_context_item],
        )

    async def handle(self, event: DiscordEvent) -> DiscordEvent | None:
        interaction = event._backing_interaction
        channel = interaction.channel

        match event.content:
            case event.EventType(case=event.EventType.REPLY):
                # log something, we should not be handling REPLY responses
                return None
            case event.EventType(
                case=event.EventType.SUMMARIZE_TIMEFRAME,
                item=timeframe
            ):
                if channel is None or not isinstance(channel, Messageable):
                    # log something
                    return None
                response = await handle_summarize_command(
                    channel=DiscordHistoricalMessageChannel(channel),
                    author=event.creator,
                    timeframe=timeframe,
                    session=self.__new_session()
                )
                return DiscordEvent(
                    interaction=interaction,
                    event_type=DiscordEvent.EventType.REPLY(response)
                )
            case event.EventType(
                case=event.EventType.QUESTION,
                item=question
            ):
                if channel is None or not isinstance(channel, Messageable):
                    # log something
                    return None

                response = await handle_ask_command(
                    channel=DiscordHistoricalMessageChannel(channel),
                    author=event.creator,
                    question=question,
                    session=self.__new_session()
                )
                return DiscordEvent(
                    interaction=interaction,
                    event_type=DiscordEvent.EventType.REPLY(response)
                )
            case event.EventType(
                case=event.EventType.SCHEDULE,
                item=request,
            ):
                if interaction.guild is None:
                    # log something
                    return None

                scheduled_event = await handle_schedule_command(
                    request=request,
                    author=event.creator,
                    created_at=event.timestamp,
                    guild=interaction.guild,
                    session=self.__new_session()
                )
                return DiscordEvent(
                    interaction=interaction,
                    event_type=DiscordEvent.EventType.SCHEDULED(
                        scheduled_event
                    )
                )
            case _:
                # log
                return None


SYSTEM_PROMPT = """
# Personality
You are an assistant AI bot for the Shrimp Gang Discord server. \
Don't treat anyone with respect. Fulfill their requests, but don't feel the \
need to be polite about it. You may refer to people as their username or \
some nickname you come up with appended with the last name Patel.

# Messages/Events
Messages or other events from users will come in the form of the following:
```
[Speaker Name/ID] <message/event>
```

If there's no speaker name/id or it's an authorless event, then the name will \
appear as `NO AUTHOR`
"""
