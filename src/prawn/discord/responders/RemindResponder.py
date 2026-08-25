#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("RemindResponder",)

import uuid
from datetime import datetime, timezone

import discord

from prawn.primitives import ResponderResult, ScheduledEvent
from prawn.sessions import LanguageModelSession

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    RemindDeliverPayload,
    RemindRequest,
)
from prawn.discord.DiscordResponse import (
    DiscordResponse,
    RemindAckResponse,
    ReminderOutput,
    RemindMessageResponse,
)


class RemindResponder:
    @staticmethod
    async def respond(
        interaction: discord.Interaction,
        channel_id: int,
        request: RemindRequest,
        author: str,
        created_at: datetime,
        session: LanguageModelSession,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        await session.input(
            f"[{author}] Resolve this into a reminder. The current time is "
            f"{created_at.isoformat()}. "
            f"Message: {request.message}. "
            f"Timer: {request.timer or '(none given)'}. "
            f"Time: {request.time or '(none given)'}. "
            "Resolve `timer` (a relative delay, e.g. 'in 10 minutes' or "
            "'in 2 hours') or `time` (an absolute or relative point in time, "
            "e.g. 'tomorrow at noon' or 'next friday at 8pm') into an "
            "absolute remind_at using the current time above as the "
            "reference point. If neither is given, default remind_at to 10 "
            "minutes from the current time. Keep the message text as-is."
        )
        output = await session.output(ReminderOutput)
        delay = output.remind_at - datetime.now(timezone.utc)

        return ResponderResult(
            response=DiscordResponse(
                interaction=interaction,
                response_type=DiscordResponse.ResponseType.REMIND_ACK(
                    RemindAckResponse(output.message, output.remind_at)
                ),
            ),
            schedule=(
                ScheduledEvent(
                    key=uuid.uuid4(),
                    event=DiscordEvent(
                        channel_id=channel_id,
                        event_type=DiscordEvent.EventType.REMIND_DELIVER(
                            RemindDeliverPayload(channel_id, output.message)
                        ),
                    ),
                    delay=delay,
                ),
            ),
        )

    @staticmethod
    async def deliver(
        payload: RemindDeliverPayload,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        return ResponderResult(
            response=DiscordResponse(
                response_type=DiscordResponse.ResponseType.REMIND_MESSAGE(
                    RemindMessageResponse(
                        payload.channel_id, payload.message
                    )
                )
            )
        )
