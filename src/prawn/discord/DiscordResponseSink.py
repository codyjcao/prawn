#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordResponseSink",)

import logging

import discord
from discord.ext import commands

from prawn.protocols import AsyncPushable, AsyncPuttable

from .adapters import MessageableChannelFetcher
from .commands import render_invite_text

from .DiscordEvent import (
    DiscordEvent, ScheduleRequest, LFGPostedPayload,
)
from .DiscordResponse import DiscordResponse, ScheduleResponse

logger = logging.getLogger(__name__)

# Discord hard-caps a message's `content` at 2000 characters, regardless of
# Nitro/boost status (that only affects what users can type client-side).
_MESSAGE_LIMIT = 2000


def _chunk_message(text: str, limit: int = _MESSAGE_LIMIT) -> list[str]:
    """Split text into <=limit-character pieces, preferring to break on a
    newline so formatting/code blocks don't get split mid-line."""
    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit)
        if split_at <= 0:
            split_at = limit
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:].lstrip("\n")
    chunks.append(remaining)
    return chunks


class DiscordResponseSink(AsyncPushable[DiscordResponse]):
    def __init__(
        self,
        bot: commands.Bot,
        event_queue: AsyncPuttable[DiscordEvent]
    ):
        self.__bot = bot
        self.__event_queue = event_queue
        self.__channel_fetcher = MessageableChannelFetcher(bot)

    async def __send_followup(
        self,
        interaction: discord.Interaction,
        message: str
    ) -> None:
        for chunk in _chunk_message(message):
            await interaction.followup.send(chunk)

    async def push(self, item: DiscordResponse):
        match item.type:
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.REPLY,
                payload=reply
            ):
                interaction = item._backing_interaction
                assert interaction is not None
                await self.__send_followup(interaction, reply)
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.SCHEDULED,
                payload=schedule_response
            ):
                interaction = item._backing_interaction
                assert interaction is not None
                scheduled_event = await self.__push_scheduled_event(
                    schedule_response
                )
                await interaction.followup.send(
                    f"Scheduled **{scheduled_event.name}** — "
                    f"{scheduled_event.url}"
                )
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.REMIND_ACK,
                payload=ack
            ):
                interaction = item._backing_interaction
                assert interaction is not None
                remind_at = discord.utils.format_dt(
                    ack.remind_at, style="f"
                )
                await self.__send_followup(
                    interaction,
                    f"I'll remind you about \"{ack.message}\" at "
                    f"{remind_at}."
                )
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.REMIND_MESSAGE,
                payload=deliver
            ):
                await self.__send_to_channel(
                    deliver.channel_id, deliver.message
                )
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.LFG_INVITE,
                payload=invite
            ):
                interaction = item._backing_interaction
                assert interaction is not None
                assert interaction.channel_id is not None
                text = render_invite_text(
                    invite.game, invite.players, invite.note
                )
                sent = await interaction.followup.send(text, wait=True)
                try:
                    await sent.add_reaction("👍")
                except discord.DiscordException:
                    logger.exception(
                        "Failed to add convenience reaction to LFG post"
                    )
                await self.__event_queue.put(
                    DiscordEvent(
                        channel_id=interaction.channel_id,
                        event_type=DiscordEvent.EventType.LFG_POSTED(
                            LFGPostedPayload(
                                sent.id,
                                invite.game,
                                invite.players,
                                invite.note,
                                invite.wait_minutes,
                            )
                        ),
                    )
                )
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.LFG_READY,
                payload=ready
            ):
                await self.__send_to_channel(ready.channel_id, ready.message)
            case DiscordResponse.ResponseType(
                kind=DiscordResponse.ResponseType.LFG_TIMEOUT,
                payload=timeout
            ):
                await self.__send_to_channel(
                    timeout.channel_id, timeout.message
                )
            case _:
                logger.error(
                    "send_item does not support outbound events of type %s",
                    item.type.name,
                )
                raise ValueError(
                    f"send_item does not support outbound "
                    f"events of type {item.type.name}"
                )

    async def __send_to_channel(self, channel_id: int, message: str) -> None:
        try:
            channel = await self.__channel_fetcher.fetch(channel_id)
            for chunk in _chunk_message(message):
                await channel.send(chunk)
        except (ValueError, discord.DiscordException):
            logger.exception(
                "Failed to deliver message to channel %s", channel_id
            )

    async def __push_scheduled_event(
        self,
        response: ScheduleResponse
    ) -> discord.ScheduledEvent:
        guild = await self.__bot.fetch_guild(response.guild_id)
        output = response.output
        match response.location:
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.STAGE,
                payload=channel
            ):
                return await guild.create_scheduled_event(
                    name=output.name,
                    description=output.description or "",
                    start_time=output.start_time,
                    end_time=output.end_time,
                    entity_type=discord.EntityType.stage_instance,
                    channel=channel,
                    privacy_level=discord.PrivacyLevel.guild_only,
                )
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.VOICE,
                payload=channel
            ):
                return await guild.create_scheduled_event(
                    name=output.name,
                    description=output.description or "",
                    start_time=output.start_time,
                    end_time=output.end_time,
                    entity_type=discord.EntityType.voice,
                    channel=channel,
                    privacy_level=discord.PrivacyLevel.guild_only,
                )
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.OTHER,
                payload=event_location
            ):
                return await guild.create_scheduled_event(
                    name=output.name,
                    description=output.description or "",
                    start_time=output.start_time,
                    end_time=output.end_time,
                    entity_type=discord.EntityType.external,
                    location=event_location,
                    privacy_level=discord.PrivacyLevel.guild_only,
                )
            case _:
                raise ValueError("Event not scheduled, unknown location type.")