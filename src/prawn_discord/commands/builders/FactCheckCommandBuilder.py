#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("FactCheckCommandBuilder",)

from collections.abc import Awaitable, Callable

import discord
from discord.app_commands import CommandTree

from prawn_discord.DiscordEvent import Author, DiscordEvent, FactCheck

from .AbstractCommandBuilder import AbstractCommandBuilder


class FactCheckCommandBuilder(AbstractCommandBuilder[DiscordEvent]):
    @staticmethod
    def build(
        command_tree: CommandTree,
        handler: Callable[[DiscordEvent], Awaitable[None]],
    ) -> None:
        @command_tree.context_menu(name="Fact Check")
        async def fact_check(
            interaction: discord.Interaction,
            message: discord.Message,
        ) -> None:
            await interaction.response.defer()
            reference = message.reference
            resolved_reference = (
                reference.resolved
                if reference is not None
                and isinstance(reference.resolved, discord.Message)
                else None
            )
            request = FactCheck.Request(
                message_id=message.id,
                channel_id=message.channel.id,
                message_url=message.jump_url,
                author=Author(message.author.id, message.author.display_name),
                text=message.content,
                timestamp=message.created_at,
                reply_to_message_id=(
                    reference.message_id if reference is not None else None
                ),
                reply_to_message_url=(
                    resolved_reference.jump_url
                    if resolved_reference is not None
                    else None
                ),
                reply_to_message_text=(
                    resolved_reference.content
                    if resolved_reference is not None
                    else None
                ),
            )
            await handler(DiscordEvent.FACT_CHECK(
                FactCheck.Payload(interaction, request)
            ))
