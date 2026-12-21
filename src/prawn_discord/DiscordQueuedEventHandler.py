#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordQueuedEventHandler",)

import logging
from typing import Protocol

import discord

from prawn_discord.DiscordEvent import (
    Author,
    Ask,
    DiscordEvent,
    FactCheck,
    Remind,
    ScheduleEvent,
    Summarize,
)
from prawn.protocols import Replyable, ScheduledEventCreator, Sendable

logger = logging.getLogger(__name__)


class DiscordQueuedEventHandler:
    """Handles Discord events that have been retrieved from the queue."""

    class SummarizeDelegate(Protocol):
        async def summarize(
            self,
            channel_id: int,
            author: Author,
            timeframe: str | None,
            reply_target: Replyable,
        ) -> None: ...

    class AskDelegate(Protocol):
        async def ask(
            self,
            author: Author,
            request: Ask.Request,
            reply_target: Replyable,
        ) -> None: ...

    class FactCheckDelegate(Protocol):
        async def fact_check(
            self,
            requester: Author,
            request: FactCheck.Request,
            reply_target: Replyable,
        ) -> None: ...

    class RemindDelegate(Protocol):
        async def schedule_reminder(
            self,
            channel_id: int,
            author: Author,
            request: Remind.Request,
            reply_target: Replyable,
        ) -> None: ...

        async def deliver_reminder(
            self,
            message: str,
            channel: Sendable,
            author: Author,
        ) -> None: ...

    class ScheduleEventDelegate(Protocol):
        async def schedule_event(
            self,
            scheduled_event_creator: ScheduledEventCreator[
                ScheduleEvent.Request.Location
            ],
            author: Author,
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
        fact_check_delegate: FactCheckDelegate | None = None,
    ):
        self.__summarize_delegate = summarize_delegate
        self.__ask_delegate = ask_delegate
        self.__fact_check_delegate = fact_check_delegate
        self.__remind_delegate = remind_delegate
        self.__schedule_event_delegate = schedule_event_delegate
        self.__scheduled_event_creator = scheduled_event_creator
        self.__replyable_factory = replyable_factory
        self.__sendable_factory = sendable_factory

    async def handle(self, event: DiscordEvent) -> None:
        logger.debug("Handling queued Discord event kind=%s", event.kind)
        match event:
            case DiscordEvent(
                kind=DiscordEvent.SUMMARIZE,
                payload=payload,
            ):
                assert isinstance(payload, Summarize.Payload)
                await self.__summarize_delegate.summarize(
                    payload.channel_id,
                    payload.author,
                    payload.timeframe,
                    self.__replyable_factory(payload.interaction),
                )

            case DiscordEvent(
                kind=DiscordEvent.ASK,
                payload=payload,
            ):
                assert isinstance(payload, Ask.Payload)
                await self.__ask_delegate.ask(
                    payload.author,
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case DiscordEvent(
                kind=DiscordEvent.FACT_CHECK,
                payload=payload,
            ):
                assert isinstance(payload, FactCheck.Payload)
                if self.__fact_check_delegate is None:
                    raise NotImplementedError(
                        "Fact check delegate is not configured"
                    )
                await self.__fact_check_delegate.fact_check(
                    payload.author,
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
                    payload.author,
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
                    payload.author,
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
                    payload.author,
                )

            case _:
                raise NotImplementedError("Unsupported queued Discord event")
