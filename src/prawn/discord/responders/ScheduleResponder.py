#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduleResponder",)

import logging

from prawn.primitives import Responder, ResponderResult

from prawn.discord.DiscordEvent import DiscordEvent
from prawn.discord.DiscordSessionFactory import DiscordSessionFactory
from prawn.discord.DiscordResponse import (
    DiscordResponse, 
    ScheduledEventOutput,
    ScheduleResponse
)

from .DiscordInvocation import DiscordInvocation

logger = logging.getLogger(__name__)


class ScheduleResponder(Responder[DiscordEvent, DiscordResponse]):
    def __init__(self, session_factory: DiscordSessionFactory):
        self.__session_factory = session_factory

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        match event.type:
            case event.EventType(
                kind=event.EventType.SCHEDULE,
                payload=request,
            ):
                pass
            case _:
                raise ValueError(
                    "ScheduleResponder received a non-SCHEDULE event"
                )

        invocation = DiscordInvocation.from_event(event)
        if invocation.guild_id is None:
            return ResponderResult()

        session = self.__session_factory()
        await session.input(
            f"[{invocation.author_name}] Translate this into a scheduled "
            f"event. The current time is {invocation.created_at.isoformat()}. "
            f"What: {request.what}. When: {request.when}. "
            f"Description: {request.description or '(none given)'}. "
            "Resolve `when` (which may be relative, e.g. 'next friday at 8pm' "
            "or 'in 2 hours') into an absolute start_time using the current "
            "time above as the reference point. Estimate a reasonable "
            "duration_minutes if none is implied or given (default to 60)."
        )
        output = await session.output(ScheduledEventOutput)

        response = ScheduleResponse(
            guild_id=invocation.guild_id,
            location=request.location,
            output=output
        )

        return ResponderResult(
            response=DiscordResponse(
                interaction=invocation.interaction,
                response_type=DiscordResponse.ResponseType.SCHEDULED(response)
            )
        )

