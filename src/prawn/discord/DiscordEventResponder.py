#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging
import random
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands
from discord.abc import Messageable

from prawn.primitives import (
    LanguageModel, Responder, ResponderResult, ScheduledEvent
)
from prawn.sessions import LanguageModelSession

from .adapters import MessageableChannelFetcher
from .commands import (
    respond_to_ask_command,
    respond_to_summarize_command,
    respond_to_schedule_command,
    respond_to_remind_command,
)
from .DiscordEvent import DiscordEvent, RemindDeliverPayload, LFGTimeoutPayload
from .DiscordResponse import (
    DiscordResponse,
    ScheduleResponse,
    RemindAckResponse,
    RemindMessageResponse,
    LFGInviteResponse,
    LFGReadyResponse,
    LFGTimeoutResponse,
)

logger = logging.getLogger(__name__)

DEFAULT_LFG_TIMEOUT_DURATION = timedelta(minutes=30)
MAX_LFG_TIMEOUT_DURATION = timedelta(minutes=90)


@dataclass
class _LFGState:
    game: str
    players: int
    note: str | None
    channel_id: int
    participants: set[int] = field(default_factory=set)


class DiscordEventResponder(Responder[DiscordEvent, DiscordResponse]):
    def __init__(self, language_model: LanguageModel, bot: commands.Bot):
        self.__language_model = language_model
        self.__channel_fetcher = MessageableChannelFetcher(bot)
        self.__active_lfg: dict[int, _LFGState] = {}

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
                if channel is None:
                    return ResponderResult(
                        response=DiscordResponse(
                            interaction=interaction,
                            response_type=DiscordResponse.ResponseType.REPLY(
                                "Channel does not have message history."
                            )
                        )
                    )

                response = await respond_to_summarize_command(
                    channel=channel,
                    author=event.creator,
                    timeframe=timeframe,
                    session=self.__new_session()
                )
                return ResponderResult(
                    response=DiscordResponse(
                        interaction=interaction,
                        response_type=DiscordResponse.ResponseType.\
                            REPLY(response)
                    )
                )
            case event.EventType(
                kind=event.EventType.QUESTION,
                payload=question
            ):
                channel = await self.__fetch_channel(channel_id)
                response = await respond_to_ask_command(
                    channel=channel,
                    author=event.creator,
                    question=question,
                    session=self.__new_session()
                )
                return ResponderResult(
                    response=DiscordResponse(
                        interaction=interaction,
                        response_type=DiscordResponse.ResponseType.\
                            REPLY(response)
                    )
                )
            case event.EventType(
                kind=event.EventType.SCHEDULE,
                payload=schedule_request,
            ):
                guild_id = interaction.guild_id if interaction else None
                if guild_id is None:
                    logger.warning(
                        "SCHEDULE request from %s has no guild_id; "
                        "dropping",
                        event.creator,
                    )
                    return ResponderResult()

                output = await respond_to_schedule_command(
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
                return ResponderResult(
                    response=DiscordResponse(
                        interaction=interaction,
                        response_type=DiscordResponse.ResponseType.\
                            SCHEDULED(response)
                    )
                )
            case event.EventType(
                kind=event.EventType.REMIND,
                payload=remind_request,
            ):
                output = await respond_to_remind_command(
                    request=remind_request,
                    author=event.creator,
                    created_at=event.timestamp,
                    session=self.__new_session(),
                )

                delay = output.remind_at - datetime.now(timezone.utc)
                return ResponderResult(
                    response=DiscordResponse(
                        interaction=interaction,
                        response_type=DiscordResponse.ResponseType.REMIND_ACK(
                            RemindAckResponse(
                                output.message, output.remind_at
                            )
                        )
                    ),
                    schedule=(
                        ScheduledEvent(
                            key=uuid.uuid4(),
                            event=DiscordEvent(
                                channel_id=channel_id,
                                event_type=(
                                    DiscordEvent.EventType.REMIND_DELIVER(
                                        RemindDeliverPayload(
                                            channel_id, output.message
                                        )
                                    )
                                ),
                            ),
                            delay=delay,
                        ),
                    ),
                )
            case event.EventType(
                kind=event.EventType.REMIND_DELIVER,
                payload=deliver,
            ):
                return ResponderResult(
                    response=DiscordResponse(
                        response_type=DiscordResponse.ResponseType.\
                            REMIND_MESSAGE(
                            RemindMessageResponse(
                                deliver.channel_id, deliver.message
                            )
                        )
                    )
                )
            case event.EventType(
                kind=event.EventType.LFG,
                payload=lfg_request,
            ):
                return ResponderResult(
                    response=DiscordResponse(
                        interaction=interaction,
                        response_type=DiscordResponse.ResponseType.LFG_INVITE(
                            LFGInviteResponse(
                                lfg_request.game,
                                lfg_request.players,
                                lfg_request.note,
                                lfg_request.wait_minutes,
                            )
                        )
                    )
                )
            case event.EventType(
                kind=event.EventType.LFG_POSTED,
                payload=posted,
            ):
                self.__active_lfg[posted.message_id] = _LFGState(
                    game=posted.game,
                    players=posted.players,
                    note=posted.note,
                    channel_id=channel_id,
                )
                requested_duration = (
                    timedelta(minutes=posted.wait_minutes)
                    if posted.wait_minutes is not None
                    else DEFAULT_LFG_TIMEOUT_DURATION
                )
                return ResponderResult(
                    schedule=(
                        ScheduledEvent(
                            key=posted.message_id,
                            event=DiscordEvent(
                                channel_id=channel_id,
                                event_type=(
                                    DiscordEvent.EventType.LFG_TIMEOUT(
                                        LFGTimeoutPayload(posted.message_id)
                                    )
                                ),
                            ),
                            delay=min(
                                requested_duration, MAX_LFG_TIMEOUT_DURATION
                            ),
                        ),
                    )
                )
            case event.EventType(
                kind=event.EventType.LFG_REACTION,
                payload=reaction,
            ):
                state = self.__active_lfg.get(reaction.message_id)
                if state is None:
                    return ResponderResult()

                state.participants.add(reaction.user_id)
                if len(state.participants) < state.players:
                    return ResponderResult()

                del self.__active_lfg[reaction.message_id]
                party = random.sample(
                    sorted(state.participants), state.players
                )
                mentions = " ".join(f"<@{user_id}>" for user_id in party)
                message = f"Party's ready for **{state.game}**: {mentions}"
                return ResponderResult(
                    response=DiscordResponse(
                        response_type=DiscordResponse.ResponseType.LFG_READY(
                            LFGReadyResponse(state.channel_id, message)
                        )
                    ),
                    cancel=(reaction.message_id,),
                )
            case event.EventType(
                kind=event.EventType.LFG_TIMEOUT,
                payload=timeout,
            ):
                state = self.__active_lfg.pop(timeout.message_id, None)
                if state is not None:
                    mentions = " ".join(f"<@{user_id}>" 
                                        for user_id in state.participants)
                    return ResponderResult(
                        response=DiscordResponse(
                            response_type=DiscordResponse.ResponseType.\
                                LFG_TIMEOUT(
                                    LFGTimeoutResponse(
                                        state.channel_id,
                                        f"Sorry {mentions}, "
                                        f"everyone else is dead"
                                    )
                            )
                        )
                    )
                return ResponderResult()
            case _:
                logger.warning(
                    "No handler for event type %r on channel %s",
                    event.type, channel_id,
                )
                return ResponderResult()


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
