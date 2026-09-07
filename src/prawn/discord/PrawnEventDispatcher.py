#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PrawnEventDispatcher",)

from typing import Protocol
import logging

from prawn.protocols import (
    Schedulable,
    Replyable,
    Sendable,
)
from prawn.discord.adapters import (
    InteractionBackedReplyable,
    MessageableChannelFetcher,
    GuildBackedSchedulable,
    ChannelBackedSendable,
)
from prawn.discord.DiscordEvent import (
    RemindDeliverPayload,
    ScheduleRequest,
    RemindRequest,
    DiscordEvent,
    AskRequest,
)

logger = logging.getLogger(__name__)


class PrawnEventDispatcher:
    class SummarizeDelegate(Protocol):
        async def summarize(
            self,
            timeframe: str | None,
            reply_target: Replyable,
        ): ...

    class AskDelegate(Protocol):
        async def ask(
            self, 
            request: AskRequest,
            reply_target: Replyable,
        ): ...

    class RemindDelegate(Protocol):
        async def schedule_reminder(
            self, channel_id: int, creator_id: int, request: RemindRequest
        ): ...

        async def deliver_reminder(self, message: str, channel: Sendable): ...

    class ScheduleDelegate(Protocol):
        async def schedule(
            self,
            schedulable: Schedulable[ScheduleRequest.Location],
            request: ScheduleRequest,
        ):
            ...

    def __init__(
        self,
        summarize_delegate: SummarizeDelegate,
        ask_delegate: AskDelegate,
        remind_delegate: RemindDelegate,
        schedule_delegate: ScheduleDelegate,
        channel_fetcher: MessageableChannelFetcher,
        guild_schedulable: GuildBackedSchedulable,
    ):
        self.__summarize_delegate = summarize_delegate
        self.__ask_delegate = ask_delegate
        self.__remind_delegate = remind_delegate
        self.__schedule_delegate = schedule_delegate
        self.__channel_fetcher = channel_fetcher
        self.__guild_schedulable = guild_schedulable

    async def dispatch(self, event: DiscordEvent):
        invocation = event.invocation
        match event.type:
            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.SUMMARIZE,
                payload=timeframe
            ):
                assert isinstance(timeframe, str | None)
                if invocation.interaction is None:
                    logger.warning("Interaction object is null! 🫢")
                    return
                
                reply_target = InteractionBackedReplyable(
                    invocation.interaction, self.__channel_fetcher
                )

                await self.__summarize_delegate.summarize(
                    timeframe, reply_target
                )

            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.ASK,
                payload=request
            ):
                assert isinstance(request, AskRequest)
                if invocation.interaction is None:
                    logger.warning("Interaction object is null! 🫢")
                    return
                
                reply_target = InteractionBackedReplyable(
                    invocation.interaction, self.__channel_fetcher
                )
                await self.__ask_delegate.ask(request, reply_target)

            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.SCHEDULE,
                payload=request
            ):
                assert isinstance(request, ScheduleRequest)

                await self.__schedule_delegate.schedule(
                    self.__guild_schedulable, request
                )

            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.REMIND,
                payload=request
            ):
                assert isinstance(request, RemindRequest)
                if invocation.channel_id is None:
                    logger.warning("No channel id! 🥹")
                    return
                if invocation.creator_id is None:
                    logger.warning("No creator id! 💃🏿")
                    return
                
                await self.__remind_delegate.schedule_reminder(
                    invocation.channel_id, invocation.creator_id, request
                )

            case DiscordEvent.EventType(
                kind=DiscordEvent.EventType.REMIND_DELIVER,
                payload=payload
            ):
                assert isinstance(payload, RemindDeliverPayload)
                channel = ChannelBackedSendable(
                    payload.channel_id, 
                    self.__channel_fetcher
                )

                await self.__remind_delegate.deliver_reminder(
                    payload.message,
                    channel
                )

            case _:
                raise NotImplementedError("SORRY NOT YET!")
