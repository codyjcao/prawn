#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordEventDispatcher",)

from typing import Protocol

import discord

from prawn.discord.DiscordEvent import (
    DiscordEvent,
    Summarize,
    ScheduleEvent,
    Remind,
    Ask,
)
from prawn.protocols import (
    ScheduledEventCreator,
    Dispatcher,
    Replyable,
    Sendable,
)


class DiscordEventDispatcher(Dispatcher[DiscordEvent]):
    class SummarizeDelegate(Protocol):
        async def summarize(
            self,
            channel_id: int,
            timeframe: str | None,
            reply_target: Replyable,
        ) -> None: ...

    class AskDelegate(Protocol):
        async def ask(
            self,
            request: Ask.Request,
            reply_target: Replyable,
        ) -> None: ...

    class RemindDelegate(Protocol):
        async def schedule_reminder(
            self,
            channel_id: int,
            creator_id: int,
            request: Remind.Request,
            reply_target: Replyable,
        ) -> None: ...

        async def deliver_reminder(
            self,
            message: str,
            channel: Sendable,
            creator_id: int,
        ) -> None: ...

    class ScheduleEventDelegate(Protocol):
        async def schedule_event(
            self,
            scheduled_event_creator: ScheduledEventCreator[
                ScheduleEvent.Request.Location
            ],
            request: ScheduleEvent.Request,
            reply_target: Replyable,
        ) -> None: ...

    class ReplyableFactory(Protocol):
        def __call__(self, interaction: discord.Interaction) -> Replyable: ...

    class SendableFactory(Protocol):
        def __call__(self, channel_id: int) -> Sendable: ...

    def __init__(
        self,
        summarize_delegate: SummarizeDelegate,
        ask_delegate: AskDelegate,
        remind_delegate: RemindDelegate,
        schedule_event_delegate: ScheduleEventDelegate,
        scheduled_event_creator: ScheduledEventCreator[
            ScheduleEvent.Request.Location
        ],
        replyable_factory: ReplyableFactory,
        sendable_factory: SendableFactory,
    ):
        self.__summarize_delegate = summarize_delegate
        self.__ask_delegate = ask_delegate
        self.__remind_delegate = remind_delegate
        self.__schedule_event_delegate = schedule_event_delegate
        self.__scheduled_event_creator = scheduled_event_creator

        self.__replyable_factory = replyable_factory
        self.__sendable_factory = sendable_factory

    async def dispatch(self, event: DiscordEvent) -> None:
        match event:
            case DiscordEvent(
                kind=DiscordEvent.SUMMARIZE,
                payload=payload,
            ):
                assert isinstance(payload, Summarize.Payload)
                await self.__summarize_delegate.summarize(
                    payload.channel_id,
                    payload.timeframe,
                    self.__replyable_factory(payload.interaction),
                )

            case DiscordEvent(
                kind=DiscordEvent.ASK,
                payload=payload,
            ):
                assert isinstance(payload, Ask.Payload)
                await self.__ask_delegate.ask(
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case DiscordEvent(
                kind=DiscordEvent.SCHEDULE,
                payload=payload,
            ):
                assert isinstance(payload, ScheduleEvent.Payload)
                await self.__schedule_event_delegate.schedule_event(
                    self.__scheduled_event_creator,
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case DiscordEvent(
                kind=DiscordEvent.REMIND,
                payload=payload,
            ):
                assert isinstance(payload, Remind.Payload)
                await self.__remind_delegate.schedule_reminder(
                    payload.channel_id,
                    payload.creator_id,
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case DiscordEvent(
                kind=DiscordEvent.REMIND_DELIVER,
                payload=payload,
            ):
                assert isinstance(payload, Remind.DeliverPayload)
                await self.__remind_delegate.deliver_reminder(
                    payload.message,
                    self.__sendable_factory(payload.channel_id),
                    payload.creator_id,
                )

            case _:
                raise NotImplementedError(
                    "Unsupported Discord event for the dispatcher"
                )
