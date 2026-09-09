#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PrawnEventDispatcher",)

from typing import Protocol

import discord

from prawn.discord.PrawnEvent import (
    PrawnEvent,
    Summarize,
    Schedule,
    Remind,
    Ask,
)
from prawn.protocols import Replyable, Schedulable, Sendable, Dispatcher


class PrawnEventDispatcher(Dispatcher[PrawnEvent]):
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
        ) -> None: ...

    class ScheduleDelegate(Protocol):
        async def schedule(
            self,
            schedulable: Schedulable[Schedule.Request.Location],
            request: Schedule.Request,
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
        schedule_delegate: ScheduleDelegate,
        guild_schedulable: Schedulable[Schedule.Request.Location],
        replyable_factory: ReplyableFactory,
        sendable_factory: SendableFactory,
    ):
        self.__summarize_delegate = summarize_delegate
        self.__ask_delegate = ask_delegate
        self.__remind_delegate = remind_delegate
        self.__schedule_delegate = schedule_delegate
        self.__guild_schedulable = guild_schedulable

        self.__replyable_factory = replyable_factory
        self.__sendable_factory = sendable_factory

    async def dispatch(self, event: PrawnEvent) -> None:
        match event:
            case PrawnEvent(
                kind=PrawnEvent.SUMMARIZE,
                payload=payload,
            ):
                assert isinstance(payload, Summarize.Payload)
                await self.__summarize_delegate.summarize(
                    payload.channel_id,
                    payload.timeframe,
                    self.__replyable_factory(payload.interaction),
                )

            case PrawnEvent(
                kind=PrawnEvent.ASK,
                payload=payload,
            ):
                assert isinstance(payload, Ask.Payload)
                await self.__ask_delegate.ask(
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case PrawnEvent(
                kind=PrawnEvent.SCHEDULE,
                payload=payload,
            ):
                assert isinstance(payload, Schedule.Payload)
                await self.__schedule_delegate.schedule(
                    self.__guild_schedulable,
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case PrawnEvent(
                kind=PrawnEvent.REMIND,
                payload=payload,
            ):
                assert isinstance(payload, Remind.Payload)
                await self.__remind_delegate.schedule_reminder(
                    payload.channel_id,
                    payload.creator_id,
                    payload.request,
                    self.__replyable_factory(payload.interaction),
                )

            case PrawnEvent(
                kind=PrawnEvent.REMIND_DELIVER,
                payload=payload,
            ):
                assert isinstance(payload, Remind.DeliverPayload)
                await self.__remind_delegate.deliver_reminder(
                    payload.message,
                    self.__sendable_factory(payload.channel_id),
                )

            case _:
                raise NotImplementedError("Unsupported Discord event")
