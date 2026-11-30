#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("LFGView",)

from collections.abc import Awaitable, Callable
from uuid import UUID

import discord


type LFGActionHandler = Callable[
    [discord.Interaction, UUID],
    Awaitable[None],
]


class LFGView(discord.ui.View):
    def __init__(
        self,
        lfg_id: UUID,
        join_handler: LFGActionHandler,
        cancel_handler: LFGActionHandler,
    ) -> None:
        super().__init__(timeout=None)
        self.__lfg_id = lfg_id
        self.__join_handler = join_handler
        self.__cancel_handler = cancel_handler

    @discord.ui.button(
        label="Join",
        style=discord.ButtonStyle.success,
        custom_id="lfg:join",
    )
    async def join(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        await self.__join_handler(interaction, self.__lfg_id)

    @discord.ui.button(
        label="Cancel",
        style=discord.ButtonStyle.danger,
        custom_id="lfg:cancel",
    )
    async def cancel(
        self,
        interaction: discord.Interaction,
        _: discord.ui.Button,
    ) -> None:
        await self.__cancel_handler(interaction, self.__lfg_id)

    def disable(self) -> None:
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True
        self.stop()
