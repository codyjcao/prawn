#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("RemindResponder",)

from typing import Protocol
import uuid
from datetime import datetime, timezone

from prawn.primitives import Responder, ResponderResult, ScheduledEvent

from prawn.discord.DiscordEvent import (
    RemindDeliverPayload,
    RemindRequest,
    DiscordEvent,
)
from prawn.discord.DiscordSessionFactory import DiscordSessionFactory
from prawn.discord.DiscordResponse import (
    RemindMessageResponse,
    RemindAckResponse,
    DiscordResponse,
    ReminderOutput,
)

from .DiscordInvocation import DiscordInvocation


class RemindResponder(Responder[DiscordEvent, DiscordResponse]):
    class Delegate(Protocol):
        async def did_create_reminder(
            self, 
            reminder_id: uuid.UUID, 
            message: str,
            deliver_time: datetime
        ) -> None: ...

        async def did_deliver_reminder(
            self, reminder_id: uuid.UUID
        ) -> None: ...

    def __init__(
        self, 
        session_factory: DiscordSessionFactory,
        delegate: Delegate
    ):
        self.__session_factory = session_factory
        self.__delegate = delegate

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        match event.type:
            case event.EventType(
                kind=event.EventType.REMIND,
                payload=request,
            ):
                return await self.__create(event, request)
            case event.EventType(
                kind=event.EventType.REMIND_DELIVER,
                payload=payload,
            ):
                return self.__deliver(payload)
            case _:
                raise ValueError(
                    "RemindResponder received a non-REMIND event"
                )

    async def __create(
        self, event: DiscordEvent, request: RemindRequest
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        invocation = DiscordInvocation.from_event(event)
        session = self.__session_factory()
        await session.input(
            f"[{invocation.author_name}] Resolve this into a reminder. The "
            f"current time is {invocation.created_at.isoformat()}. "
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
        key = uuid.uuid4()

        await self.__delegate.did_create_reminder(
            key, output.message, output.remind_at
        )

        return ResponderResult(
            response=DiscordResponse(
                interaction=invocation.interaction,
                response_type=DiscordResponse.ResponseType.REMIND_ACK(
                    RemindAckResponse(output.message, output.remind_at)
                ),
            ),
            schedule=(
                ScheduledEvent(
                    key=key,
                    event=DiscordEvent(
                        channel_id=invocation.channel_id,
                        event_type=DiscordEvent.EventType.REMIND_DELIVER(
                            RemindDeliverPayload(
                                invocation.channel_id, output.message
                            )
                        ),
                    ),
                    delay=delay,
                ),
            ),
        )

    @staticmethod
    def __deliver(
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
