#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = (
    "LFGResponder",
    "DEFAULT_LFG_TIMEOUT_DURATION",
    "MAX_LFG_TIMEOUT_DURATION",
)

from datetime import timedelta

from prawn.primitives import ResponderResult, ScheduledEvent

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    LFGPostedPayload,
    LFGReactionPayload,
    LFGRequest,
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


class LFGResponder:
    def __init__(self, tracker: LFGTracker | None = None):
        self.__tracker = tracker or LFGTracker()

    async def respond(
        self,
        invocation: DiscordInvocation,
        request: LFGRequest,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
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

    async def posted(
        self,
        channel_id: int,
        payload: LFGPostedPayload,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        self.__tracker.create(
            message_id=payload.message_id,
            game=payload.game,
            players=payload.players,
            note=payload.note,
            channel_id=channel_id,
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
                        channel_id=channel_id,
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

    async def react(
        self,
        payload: LFGReactionPayload,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
        party = self.__tracker.react(payload.message_id, payload.user_id)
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

    async def timeout(
        self,
        payload: LFGTimeoutPayload,
    ) -> ResponderResult[DiscordEvent, DiscordResponse]:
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
