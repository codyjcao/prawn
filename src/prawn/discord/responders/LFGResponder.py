#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = (
    "LFGResponder",
    "DEFAULT_LFG_TIMEOUT_DURATION",
    "MAX_LFG_TIMEOUT_DURATION",
)

from typing import Protocol
from datetime import timedelta

from prawn.primitives import Responder, ResponderResult, ScheduledEvent

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    LFGTimeoutPayload,
)
from prawn.discord.DiscordResponse import (
    DiscordResponse,
    LFGInviteResponse,
    LFGReadyResponse,
    LFGTimeoutResponse,
)
from prawn.discord.repositories import LFGTracker

from .DiscordInvocation import DiscordInvocation

DEFAULT_LFG_TIMEOUT_DURATION = timedelta(minutes=30)
MAX_LFG_TIMEOUT_DURATION = timedelta(minutes=90)


class LFGResponder(Responder[DiscordEvent, DiscordResponse]):
    """Routes events within the LFG lifecycle to a specialized responder."""
    
    def __init__(self, tracker: LFGTracker | None = None):
        tracker = tracker or LFGTracker()
        self.__responders: dict[
            DiscordEvent.EventType, Responder[DiscordEvent, DiscordResponse]
        ] = {
            DiscordEvent.EventType.LFG: self.Request(),
            DiscordEvent.EventType.LFG_POSTED: self.Posted(tracker),
            DiscordEvent.EventType.LFG_REACTION: self.Reaction(tracker),
            DiscordEvent.EventType.LFG_TIMEOUT: self.Timeout(tracker),
        }

    async def respond(
        self, event: DiscordEvent
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        responder = self.__responders.get(event.type.kind)
        if responder is None:
            raise ValueError("LFGResponder received a non-LFG event")
        return await responder.respond(event)

    class Request(Responder[DiscordEvent, DiscordResponse]):
        async def respond(
            self, event: DiscordEvent
        ) -> ResponderResult[DiscordEvent, DiscordResponse]:
            match event.type:
                case event.EventType(
                    kind=event.EventType.LFG,
                    payload=request,
                ):
                    pass
                case _:
                    raise ValueError(
                        "LFG Request responder received a non-LFG event"
                    )

            invocation = DiscordInvocation.from_event(event)
            return ResponderResult(
                response=DiscordResponse(
                    interaction=invocation.interaction,
                    response_type=DiscordResponse.ResponseType.LFG_INVITE(
                        LFGInviteResponse(
                            request.game,
                            request.players,
                            request.note,
                            request.wait_minutes,
                        )
                    ),
                )
            )

    class Posted(Responder[DiscordEvent, DiscordResponse]):
        def __init__(self, tracker: LFGTracker):
            self.__tracker = tracker

        async def respond(
            self, event: DiscordEvent
        ) -> ResponderResult[DiscordEvent, DiscordResponse]:
            match event.type:
                case event.EventType(
                    kind=event.EventType.LFG_POSTED,
                    payload=payload,
                ):
                    pass
                case _:
                    raise ValueError(
                        "LFG Posted responder received a non-POSTED event"
                    )

            self.__tracker.create(
                message_id=payload.message_id,
                game=payload.game,
                players=payload.players,
                note=payload.note,
                channel_id=event.channel_id,
            )
            requested_duration = (
                timedelta(minutes=payload.wait_minutes)
                if payload.wait_minutes is not None
                else DEFAULT_LFG_TIMEOUT_DURATION
            )
            return ResponderResult(
                schedule=(
                    ScheduledEvent(
                        key=payload.message_id,
                        event=DiscordEvent(
                            channel_id=event.channel_id,
                            event_type=DiscordEvent.EventType.LFG_TIMEOUT(
                                LFGTimeoutPayload(payload.message_id)
                            ),
                        ),
                        delay=min(
                            requested_duration, MAX_LFG_TIMEOUT_DURATION
                        ),
                    ),
                )
            )

    class Reaction(Responder[DiscordEvent, DiscordResponse]):
        def __init__(self, tracker: LFGTracker):
            self.__tracker = tracker

        async def respond(
            self, event: DiscordEvent
        ) -> ResponderResult[DiscordEvent, DiscordResponse]:
            match event.type:
                case event.EventType(
                    kind=event.EventType.LFG_REACTION,
                    payload=payload,
                ):
                    pass
                case _:
                    raise ValueError(
                        "LFG Reaction responder received a non-REACTION event"
                    )

            party = self.__tracker.react(
                payload.message_id, payload.user_id
            )
            if party is None:
                return ResponderResult()

            mentions = " ".join(
                f"<@{user_id}>" for user_id in party.participants
            )
            message = f"Party's ready for **{party.game}**: {mentions}"
            return ResponderResult(
                response=DiscordResponse(
                    response_type=DiscordResponse.ResponseType.LFG_READY(
                        LFGReadyResponse(party.channel_id, message)
                    )
                ),
                cancel=(payload.message_id,),
            )

    class Timeout(Responder[DiscordEvent, DiscordResponse]):
        def __init__(self, tracker: LFGTracker):
            self.__tracker = tracker

        async def respond(
            self, event: DiscordEvent
        ) -> ResponderResult[DiscordEvent, DiscordResponse]:
            match event.type:
                case event.EventType(
                    kind=event.EventType.LFG_TIMEOUT,
                    payload=payload,
                ):
                    pass
                case _:
                    raise ValueError(
                        "LFG Timeout responder received a non-TIMEOUT event"
                    )

            party = self.__tracker.expire(payload.message_id)
            if party is None:
                return ResponderResult()

            mentions = " ".join(
                f"<@{user_id}>" for user_id in party.participants
            )
            return ResponderResult(
                response=DiscordResponse(
                    response_type=DiscordResponse.ResponseType.LFG_TIMEOUT(
                        LFGTimeoutResponse(
                            party.channel_id,
                            f"Sorry {mentions}, everyone else is dead",
                        )
                    )
                )
            )
