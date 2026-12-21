#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteRemindDelegate",)

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import discord

from prawn_discord.DiscordEvent import Author, Remind, DiscordEvent
from prawn_discord.sessions.DiscordSessionFactory import DiscordSessionFactory
from prawn_discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler
from prawn.protocols import EventTimer, Replyable, Sendable

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReminderOutput:
    message: str
    remind_at: datetime


class ConcreteRemindDelegate(DiscordQueuedEventHandler.RemindDelegate):
    PROMPT = (
        "Resolve this reminder request into an absolute reminder time. "
        "The current time is {current_time}. "
        "Message: {message}. "
        "Timer: {timer}. "
        "Time: {time}. "
        "A timer is a relative delay, such as 'in 10 minutes'. A time is "
        "an absolute or relative point in time, such as 'tomorrow at noon'. "
        "If neither is provided, use 10 minutes from the current time. "
        "Return a timezone-aware remind_at value and keep the message "
        "exactly as provided."
    )

    def __init__(
        self,
        session_factory: DiscordSessionFactory,
        event_timer: EventTimer[DiscordEvent],
    ):
        self.__session_factory = session_factory
        self.__event_timer = event_timer

    async def schedule_reminder(
        self,
        channel_id: int,
        author: Author,
        request: Remind.Request,
        reply_target: Replyable,
    ) -> None:
        session = self.__session_factory()
        current_time = datetime.now(timezone.utc)
        await session.input(
            f"[{author.display_name or 'NO AUTHOR'} ({author.id})] "
            + self.PROMPT.format(
                current_time=current_time.isoformat(),
                message=request.message,
                timer=request.timer or "(none provided)",
                time=request.time or "(none provided)",
            )
        )
        output = await session.output(ReminderOutput)
        logger.info(
            "Resolved reminder channel_id=%d creator_id=%d remind_at=%s",
            channel_id,
            author.id,
            output.remind_at.isoformat(),
        )

        await self.__event_timer.enqueue_at(
            output.remind_at,
            DiscordEvent.REMIND_DELIVER(
                Remind.DeliverPayload(
                    channel_id,
                    author,
                    output.message,
                )
            ),
        )

        remind_at = discord.utils.format_dt(output.remind_at, style="f")
        await reply_target.reply(
            f'I\'ll remind you about "{output.message}" at {remind_at}.'
        )
        logger.info(
            "Scheduled reminder channel_id=%d creator_id=%d",
            channel_id,
            author.id,
        )

    async def deliver_reminder(
        self,
        message: str,
        channel: Sendable,
        author: Author,
    ) -> None:
        await channel.send(f"<@{author.id}> {message}")
        logger.info(
            "Delivered reminder creator_id=%d author_name=%s",
            author.id,
            author.display_name,
        )
