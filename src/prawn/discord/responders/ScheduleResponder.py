#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduleResponder",)

import logging

from prawn.primitives import ResponderResult
from prawn.sessions import LanguageModelSession

from prawn.discord.DiscordEvent import ScheduleRequest, DiscordEvent
from prawn.discord.DiscordResponse import (
    DiscordResponse, 
    ScheduledEventOutput,
    ScheduleResponse
)

from .DiscordInvocation import DiscordInvocation

logger = logging.getLogger(__name__)


class ScheduleResponder:

    @staticmethod
    async def respond(
        invocation: DiscordInvocation,
        request: ScheduleRequest,
        session: LanguageModelSession
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        if invocation.guild_id is None:
            return ResponderResult()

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

