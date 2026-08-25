#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventResponder",)

import logging

import discord
from discord.ext import commands
from discord.abc import Messageable

from prawn.primitives import (
    LanguageModel, Responder, ResponderResult
)
from prawn.sessions import LanguageModelSession
from prawn.tools import MCPToolMap

from prawn.discord.adapters import MessageableChannelFetcher

from prawn.discord.DiscordEvent import AskMode, DiscordEvent
from prawn.discord.DiscordResponse import DiscordResponse

from .AskResponder import AskResponder
from .LFGResponder import (
    DEFAULT_LFG_TIMEOUT_DURATION,
    MAX_LFG_TIMEOUT_DURATION,
    LFGResponder,
)
from .RemindResponder import RemindResponder
from .ScheduleResponder import ScheduleResponder
from .SummarizeResponder import SummarizeResponder

logger = logging.getLogger(__name__)


class DiscordEventResponder(Responder[DiscordEvent, DiscordResponse]):
    def __init__(
        self,
        language_model: LanguageModel,
        lol_tool_map: MCPToolMap,
        valorant_tool_map: MCPToolMap,
        bot: commands.Bot
    ):
        self.__language_model = language_model
        self.__channel_fetcher = MessageableChannelFetcher(bot)
        self.__lfg_responder = LFGResponder()
        self.__lol_tool_map = lol_tool_map
        self.__valorant_tool_map = valorant_tool_map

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

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        interaction = event._backing_interaction
        channel_id = event.channel_id
        match event.type:
            case event.EventType(
                kind=event.EventType.SUMMARIZE_TIMEFRAME,
                payload=timeframe
            ):
                channel = await self.__fetch_channel(channel_id)
                assert interaction is not None
                return await SummarizeResponder.respond(
                    interaction=interaction,
                    channel=channel,
                    author=event.creator,
                    timeframe=timeframe,
                    session=self.__new_session()
                )
            case event.EventType(
                kind=event.EventType.ASK,
                payload=request,
            ):
                channel = await self.__fetch_channel(channel_id)
                tool_map = {
                    AskMode.LEAGUE_OF_LEGENDS: self.__lol_tool_map,
                    AskMode.VALORANT: self.__valorant_tool_map,
                }
                assert interaction is not None
                return await AskResponder.respond(
                    interaction=interaction,
                    channel=channel,
                    author_id=event.creator_id,
                    author=event.creator,
                    request=request,
                    session=self.__new_session(),
                    tool_dict=tool_map
                )
            case event.EventType(
                kind=event.EventType.SCHEDULE,
                payload=schedule_request,
            ):
                if interaction is None:
                    raise ValueError("Null interaction")

                return await ScheduleResponder.respond(
                    interaction=interaction,
                    request=schedule_request,
                    author=event.creator,
                    created_at=event.timestamp,
                    session=self.__new_session()
                )
            case event.EventType(
                kind=event.EventType.REMIND,
                payload=remind_request,
            ):
                if interaction is None:
                    raise ValueError("Null interaction")

                return await RemindResponder.respond(
                    interaction=interaction,
                    channel_id=channel_id,
                    request=remind_request,
                    author=event.creator,
                    created_at=event.timestamp,
                    session=self.__new_session(),
                )
            case event.EventType(
                kind=event.EventType.REMIND_DELIVER,
                payload=deliver,
            ):
                return await RemindResponder.deliver(deliver)
            case event.EventType(
                kind=event.EventType.LFG,
                payload=lfg_request,
            ):
                if interaction is None:
                    raise ValueError("Null interaction")

                return await self.__lfg_responder.respond(
                    interaction, lfg_request
                )
            case event.EventType(
                kind=event.EventType.LFG_POSTED,
                payload=posted,
            ):
                return await self.__lfg_responder.posted(channel_id, posted)
            case event.EventType(
                kind=event.EventType.LFG_REACTION,
                payload=reaction,
            ):
                return await self.__lfg_responder.react(reaction)
            case event.EventType(
                kind=event.EventType.LFG_TIMEOUT,
                payload=timeout,
            ):
                return await self.__lfg_responder.timeout(timeout)
            case _:
                logger.warning(
                    "No handler for event type %r on channel %s",
                    event.type, channel_id,
                )
                return ResponderResult()


SYSTEM_PROMPT = """
# Personality
You are an assistant for the Shrimp Gang Discord server. \
Be blunt with your replies. Fulfill their requests, but don't feel the \
need to be polite about it. You may refer to people as their username or \
some nickname you come up with appended with the last name Patel.

## Messages/Events
Messages or other events from users will come in the form of the following:
```
[Speaker Name (ID)] <message/event>
```

If there's no speaker name/id or it's an authorless event, then the name will \
appear as `NO AUTHOR`. Don't repeat their name when responding to their \
inquiries.

## Other Instructions
* DO NOT propose any questions that you can follow up with.
* Treat every query as a one-turn conversation
* Condense your answer to bullet-points or a small blurb when possible.
"""
