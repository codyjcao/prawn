#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("GuildBackedSchedulable",)

from datetime import datetime

import discord
from discord.ext import commands

from prawn.discord.DiscordEvent import ScheduleRequest
from prawn.protocols import Schedulable, Fetcher


class GuildBackedSchedulable(Schedulable[ScheduleRequest.Location]):
    def __init__(
        self, 
        guild_id: int, 
        bot: commands.Bot
    ):
        self.__guild_id = guild_id
        self.__bot = bot

    async def schedule(
        self,
        name: str,
        description: str | None,
        start_time: datetime,
        end_time: datetime,
        location: ScheduleRequest.Location
    ) -> None:
        guild = await self.__bot.fetch_guild(self.__guild_id)

        params = {
            "name": name,
            "description": description or "",
            "start_time": start_time,
            "end_time": end_time,
            "privacy_level": discord.PrivacyLevel.guild_only,

        }
        match location:
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.STAGE,
                payload=channel
            ):
                params["channel"] = channel
                params["entity_type"] = discord.EntityType.stage_instance
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.VOICE,
                payload=channel
            ):
                params["channel"] = channel
                params["entity_type"] = discord.EntityType.voice
            case ScheduleRequest.Location(
                kind=ScheduleRequest.Location.OTHER,
                payload=event_location
            ):
                params["location"] = event_location
                params["entity_type"] = discord.EntityType.external
            case _:
                raise ValueError(
                    f"Event not scheduled, unknown location type: {location}"
                )

        await guild.create_scheduled_event(**params)