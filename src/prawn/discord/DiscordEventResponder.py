#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging

import discord
from discord.ext import commands
from discord.abc import Messageable

from prawn.primitives import LanguageModel, Responder
from prawn.sessions import LanguageModelSession

from .adapters import MessageableChannelFetcher
from .commands import (
    handle_ask_command,
    handle_summarize_command,
    handle_schedule_command,
    handle_remind_command,
)
from .DiscordEvent import DiscordEvent
from .DiscordResponse import DiscordResponse, ScheduleResponse, RemindResponse

logger = logging.getLogger(__name__)


class DiscordEventResponder(Responder[DiscordEvent, DiscordResponse]):
    def __init__(self, language_model: LanguageModel, bot: commands.Bot):
        self.__language_model = language_model
        self.__channel_fetcher = MessageableChannelFetcher(bot)

    async def __fetch_channel(self, channel_id: int) -> Messageable | None:
        try:
            return await self.__channel_fetcher.fetch(channel_id)
        except (ValueError, discord.DiscordException):
            return None

    def __new_session(self) -> LanguageModelSession:
        system_context_item = self.__language_model.make_context_item(
            role=LanguageModel.ContextItem.Role.SYSTEM,
            content=LanguageModel.ContextItem.Content.TEXT(SYSTEM_PROMPT)
        )
        return LanguageModelSession(
            language_model=self.__language_model,
            context=[system_context_item],
        )

    async def respond(self, event: DiscordEvent) -> DiscordResponse | None:
        interaction = event._backing_interaction
        channel_id = event.channel_id

        match event.type:
            case event.EventType(
                kind=event.EventType.SUMMARIZE_TIMEFRAME,
                payload=timeframe
            ):
                channel = await self.__fetch_channel(channel_id)
                if channel is None:
                    return DiscordResponse(
                        interaction=interaction,
                        kind=DiscordResponse.Kind.REPLY(
                            "Channel does not have message history."
                        )
                    )

                response = await handle_summarize_command(
                    channel=channel,
                    author=event.creator,
                    timeframe=timeframe,
                    session=self.__new_session()
                )
                return DiscordResponse(
                    interaction=interaction,
                    kind=DiscordResponse.Kind.REPLY(response)
                )
            case event.EventType(
                kind=event.EventType.QUESTION,
                payload=question
            ):
                channel = await self.__fetch_channel(channel_id)
                response = await handle_ask_command(
                    channel=channel,
                    author=event.creator,
                    question=question,
                    session=self.__new_session()
                )
                return DiscordResponse(
                    interaction=interaction,
                    kind=DiscordResponse.Kind.REPLY(response)
                )
            case event.EventType(
                kind=event.EventType.SCHEDULE,
                payload=schedule_request,
            ):
                guild_id = interaction.guild_id
                if guild_id is None:
                    logger.warning(
                        "SCHEDULE request from %s has no guild_id; "
                        "dropping",
                        event.creator,
                    )
                    return None

                output = await handle_schedule_command(
                    request=schedule_request,
                    author=event.creator,
                    created_at=event.timestamp,
                    session=self.__new_session(),
                )

                response = ScheduleResponse(
                    guild_id=guild_id,
                    location=schedule_request.location,
                    output=output,
                )
                return DiscordResponse(
                    interaction=interaction,
                    kind=DiscordResponse.Kind.SCHEDULED(response)
                )
            case event.EventType(
                kind=event.EventType.REMIND,
                payload=remind_request,
            ):
                output = await handle_remind_command(
                    request=remind_request,
                    author=event.creator,
                    created_at=event.timestamp,
                    session=self.__new_session(),
                )

                response = RemindResponse(
                    channel_id=channel_id,
                    output=output,
                )
                return DiscordResponse(
                    interaction=interaction,
                    kind=DiscordResponse.Kind.REMINDED(response)
                )
            case _:
                logger.warning(
                    "No handler for event type %r on channel %s",
                    event.type, channel_id,
                )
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
