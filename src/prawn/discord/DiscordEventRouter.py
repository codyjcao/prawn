#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventDispatcher",)

from typing import Protocol
import logging

from prawn.sessions import LanguageModelSession
from prawn.protocols import (
    Replyable,
    Sendable,
    Schedulable,
)
from prawn.discord.adapters import (
    ChannelBackedSendable,
    MessageableChannelFetcher,
    InteractionBackedReplyable,
    DiscordGuildSchedulable,

)
from prawn.discord.DiscordEvent import (
    AskRequest,
    ScheduleRequest,
    DiscordEvent,
    RemindRequest,
    RemindDeliverPayload,
)


logger = logging.getLogger(__name__)


class DiscordEventDispatcher:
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
        # event repository delegate goes here? --> SHOULD EXIST ONE LAYER UP
    ):
        self.__summarize_delegate = summarize_delegate
        self.__ask_delegate = ask_delegate
        self.__remind_delegate = remind_delegate
        self.__schedule_delegate = schedule_delegate
        self.__channel_fetcher = channel_fetcher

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

                if invocation.interaction is None:
                    logger.warning("Interaction object is null! 🫢")
                    return

                if invocation.interaction.guild_id is None:
                    logger.warning("Guild ID is null! 😒")
                    return

                guild = DiscordGuildSchedulable(guild_id)

                await self.__schedule_delegate.schedule(
                    self.__event_schedulable, request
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

    class Summarizer(SummarizeDelegate):
        # init
        ## language model session --> LLM interaction
        ## discord_event_sink --> dispatch event
        ## channel_fetcher --> tool usage
        def __init__(
            self,
            session: LanguageModelSession,
            channel_fetcher: MessageableChannelFetcher
        ):
            self.__session = session
            self.__channel_fetcher = channel_fetcher

        async def summarize(
            self,
            timeframe: str | None,
            reply_target: Replyable,
        ):
            ...

    class TestAsk(AskDelegate):
        # init
        ## language_model_session
        ##

        ...

