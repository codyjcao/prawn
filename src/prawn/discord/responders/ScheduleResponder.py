#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ScheduleResponder",)

import logging
from datetime import datetime

import discord

from prawn.primitives import ResponderResult
from prawn.sessions import LanguageModelSession

from prawn.discord.DiscordEvent import ScheduleRequest, DiscordEvent
from prawn.discord.DiscordResponse import (
    DiscordResponse, 
    ScheduledEventOutput,
    ScheduleResponse
)

logger = logging.getLogger(__name__)


class ScheduleResponder:

    @staticmethod
    async def respond(
        interaction: discord.Interaction,
        request: ScheduleRequest,
        author: str,
        created_at: datetime,
        session: LanguageModelSession
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        if interaction.guild_id is None:
            return ResponderResult()

        await session.input(
            f"[{author}] Translate this into a scheduled event. The current "
            f"time is {created_at.isoformat()}. "
            f"What: {request.what}. When: {request.when}. "
            f"Description: {request.description or '(none given)'}. "
            "Resolve `when` (which may be relative, e.g. 'next friday at 8pm' "
            "or 'in 2 hours') into an absolute start_time using the current "
            "time above as the reference point. Estimate a reasonable "
            "duration_minutes if none is implied or given (default to 60)."
        )
        output = await session.output(ScheduledEventOutput)

        response = ScheduleResponse(
            guild_id=interaction.guild_id,
            location=request.location,
            output=output
        )

        return ResponderResult(
            response=DiscordResponse(
                interaction=interaction,
                response_type=DiscordResponse.ResponseType.SCHEDULED(response)
            )
        )

