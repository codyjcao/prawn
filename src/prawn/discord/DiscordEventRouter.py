#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventRouter",)

import logging

from discord.ext import commands

from prawn.primitives import (
    LanguageModel, Responder, ResponderResult
)
from prawn.tools import MCPToolMap

from prawn.discord.adapters import MessageableChannelFetcher

from prawn.discord.DiscordEvent import AskMode, DiscordEvent
from prawn.discord.DiscordResponse import DiscordResponse

from .DiscordSessionFactory import DiscordSessionFactory
from .responders.AskResponder import AskResponder
from .responders.LFGResponder import LFGResponder
from .responders.RemindResponder import RemindResponder
from .responders.ScheduleResponder import ScheduleResponder
from .responders.SummarizeResponder import SummarizeResponder

logger = logging.getLogger(__name__)


class DiscordEventRouter(Responder[DiscordEvent, DiscordResponse]):
    def __init__(
        self,
        language_model: LanguageModel,
        lol_tool_map: MCPToolMap,
        valorant_tool_map: MCPToolMap,
        bot: commands.Bot
    ):
        session_factory = DiscordSessionFactory(language_model)
        channel_fetcher = MessageableChannelFetcher(bot)
        ask_responder = AskResponder(
            session_factory=session_factory,
            channel_fetcher=channel_fetcher,
            tool_maps={
                AskMode.LEAGUE_OF_LEGENDS: lol_tool_map,
                AskMode.VALORANT: valorant_tool_map,
            },
        )
        summarize_responder = SummarizeResponder(
            session_factory=session_factory,
            channel_fetcher=channel_fetcher,
        )
        schedule_responder = ScheduleResponder(session_factory)
        remind_responder = RemindResponder(session_factory)
        lfg_responder = LFGResponder()

        self.__responders: dict[
            DiscordEvent.EventType, 
            Responder[DiscordEvent, DiscordResponse]
        ] = {
            DiscordEvent.EventType.SUMMARIZE_TIMEFRAME: summarize_responder,
            DiscordEvent.EventType.ASK: ask_responder,
            DiscordEvent.EventType.SCHEDULE: schedule_responder,
            DiscordEvent.EventType.REMIND: remind_responder,
            DiscordEvent.EventType.REMIND_DELIVER: remind_responder,
            DiscordEvent.EventType.LFG: lfg_responder,
            DiscordEvent.EventType.LFG_POSTED: lfg_responder,
            DiscordEvent.EventType.LFG_REACTION: lfg_responder,
            DiscordEvent.EventType.LFG_TIMEOUT: lfg_responder,
        }

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        responder = self.__responders.get(event.type.kind)
        if responder is None:
            logger.warning(
                "No handler for event type %r on channel %s",
                event.type,
                event.channel_id,
            )
            return ResponderResult()

        return await responder.respond(event)
