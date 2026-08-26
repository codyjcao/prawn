#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordInvocation",)

from dataclasses import dataclass
from datetime import datetime

import discord

from prawn.discord.DiscordEvent import DiscordEvent


@dataclass(frozen=True)
class DiscordInvocation:
    """Discord metadata shared by interaction-backed responders."""

    interaction: discord.Interaction
    channel_id: int
    guild_id: int | None
    author_id: int
    author_name: str
    created_at: datetime

    @classmethod
    def from_event(cls, event: DiscordEvent) -> "DiscordInvocation":
        interaction = event._backing_interaction
        if interaction is None:
            raise ValueError("Interaction-backed event has no interaction")

        return cls(
            interaction=interaction,
            channel_id=event.channel_id,
            guild_id=interaction.guild_id,
            author_id=event.creator_id,
            author_name=event.creator,
            created_at=event.timestamp,
        )
