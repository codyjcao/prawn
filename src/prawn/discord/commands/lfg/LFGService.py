#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = (
    "DEFAULT_LFG_WAIT_MINUTES",
    "LFGService",
    "LFGStatus",
    "MAX_LFG_WAIT_MINUTES",
)

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from uuid import UUID, uuid4

import discord
from discord.abc import Messageable

from prawn.discord.DiscordEvent import LFG
from prawn.protocols import Fetcher

from .LFGView import LFGView


DEFAULT_LFG_WAIT_MINUTES = 30
MAX_LFG_WAIT_MINUTES = 90

logger = logging.getLogger(__name__)


class LFGStatus(Enum):
    ACTIVE = "active"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass(slots=True)
class _LFGState:
    lfg_id: UUID
    creator_id: int
    channel_id: int
    game: str
    players: int
    note: str | None
    expires_at: datetime
    participants: set[int] = field(default_factory=set)
    status: LFGStatus = LFGStatus.ACTIVE
    message_id: int | None = None
    view: LFGView | None = None
    expiration_task: asyncio.Task[None] | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)


class LFGService:
    def __init__(
        self,
        channel_fetcher: Fetcher[Messageable, int],
    ) -> None:
        self.__channel_fetcher = channel_fetcher
        self.__active: dict[UUID, _LFGState] = {}

    async def __call__(self, payload: LFG.Payload) -> None:
        await self.create(payload)

    async def create(self, payload: LFG.Payload) -> None:
        request = payload.request
        wait_minutes = min(
            request.wait_minutes or DEFAULT_LFG_WAIT_MINUTES,
            MAX_LFG_WAIT_MINUTES,
        )
        state = _LFGState(
            lfg_id=uuid4(),
            creator_id=payload.creator_id,
            channel_id=payload.channel_id,
            game=request.game,
            players=request.players,
            note=request.note,
            expires_at=(
                datetime.now(timezone.utc)
                + timedelta(minutes=wait_minutes)
            ),
            participants={payload.creator_id},
            status=(
                LFGStatus.FILLED
                if request.players == 1
                else LFGStatus.ACTIVE
            ),
        )
        self.__active[state.lfg_id] = state
        if state.status is LFGStatus.ACTIVE:
            state.view = LFGView(
                state.lfg_id,
                self.join,
                self.cancel,
            )

            try:
                message = await payload.interaction.followup.send(
                    content=self.__render(state),
                    view=state.view,
                    wait=True,
                )
            except BaseException:
                self.__active.pop(state.lfg_id, None)
                raise

            state.message_id = message.id
            expiration_task = asyncio.create_task(
                self.__expire_at(state.lfg_id, state.expires_at)
            )
            expiration_task.add_done_callback(
                self.__handle_expiration_result
            )
            state.expiration_task = expiration_task

        elif state.status is LFGStatus.FILLED:
            try:
                await payload.interaction.followup.send(
                    content=self.__render(state)
                )
            finally:
                self.__active.pop(state.lfg_id, None)

    async def join(
        self,
        interaction: discord.Interaction,
        lfg_id: UUID,
    ) -> None:
        await interaction.response.defer()
        state = self.__active.get(lfg_id)
        if state is None:
            await self.__send_ephemeral(
                interaction,
                "This LFG is no longer active.",
            )
            return

        async with state.lock:
            if state.status is not LFGStatus.ACTIVE:
                await self.__send_ephemeral(
                    interaction,
                    "This LFG is no longer accepting players.",
                )
                return

            user_id = interaction.user.id
            if user_id in state.participants:
                await self.__send_ephemeral(
                    interaction,
                    "You have already joined this LFG.",
                )
                return

            state.participants.add(user_id)
            if len(state.participants) >= state.players:
                state.status = LFGStatus.FILLED
                assert state.view is not None
                state.view.disable()

            await interaction.edit_original_response(
                content=self.__render(state),
                view=state.view,
            )
            if state.status is LFGStatus.FILLED:
                self.__cancel_expiration(state)
                self.__active.pop(state.lfg_id, None)

    async def cancel(
        self,
        interaction: discord.Interaction,
        lfg_id: UUID,
    ) -> None:
        await interaction.response.defer()
        state = self.__active.get(lfg_id)
        if state is None:
            await self.__send_ephemeral(
                interaction,
                "This LFG is no longer active.",
            )
            return

        async with state.lock:
            if interaction.user.id != state.creator_id:
                await self.__send_ephemeral(
                    interaction,
                    "Only the LFG creator can cancel it.",
                )
                return

            if state.status is not LFGStatus.ACTIVE:
                await self.__send_ephemeral(
                    interaction,
                    "This LFG is already closed.",
                )
                return

            state.status = LFGStatus.CANCELLED
            assert state.view is not None
            state.view.disable()
            await interaction.edit_original_response(
                content=self.__render(state),
                view=state.view,
            )
            self.__cancel_expiration(state)
            self.__active.pop(state.lfg_id, None)

    async def expire(self, lfg_id: UUID) -> None:
        state = self.__active.get(lfg_id)
        if state is None:
            return

        async with state.lock:
            if state.status is not LFGStatus.ACTIVE:
                return

            state.status = LFGStatus.EXPIRED
            assert state.message_id is not None
            assert state.view is not None
            state.view.disable()

            channel = await self.__channel_fetcher.fetch(state.channel_id)
            message = await channel.fetch_message(state.message_id)
            await message.edit(
                content=self.__render(state),
                view=state.view,
            )
            state.expiration_task = None
            self.__active.pop(state.lfg_id, None)

    async def __expire_at(
        self,
        lfg_id: UUID,
        expires_at: datetime,
    ) -> None:
        now = datetime.now(expires_at.tzinfo)
        delay = max((expires_at - now).total_seconds(), 0)
        await asyncio.sleep(delay)
        await self.expire(lfg_id)

    @staticmethod
    def __cancel_expiration(state: _LFGState) -> None:
        if state.expiration_task is None:
            return
        state.expiration_task.cancel()
        state.expiration_task = None

    @staticmethod
    def __handle_expiration_result(
        task: asyncio.Task[None],
    ) -> None:
        if task.cancelled():
            return
        try:
            task.result()
        except Exception:
            logger.exception("Failed to expire an LFG")

    @staticmethod
    async def __send_ephemeral(
        interaction: discord.Interaction,
        message: str,
    ) -> None:
        await interaction.followup.send(message, ephemeral=True)

    @staticmethod
    def __render(state: _LFGState) -> str:
        participants = " ".join(
            f"<@{participant_id}>"
            for participant_id in sorted(state.participants)
        )
        heading = {
            LFGStatus.ACTIVE: (
                f"Looking for **{state.players}** for **{state.game}**"
            ),
            LFGStatus.FILLED: f"Party ready for **{state.game}**!",
            LFGStatus.CANCELLED: f"LFG for **{state.game}** cancelled.",
            LFGStatus.EXPIRED: (f"LFG for **{state.game}** expired. "
                                f"Sorry <@{state.creator_id}>; no one wants "
                                f"to play with you!"),
        }[state.status]
        text = (
            f"{heading}\n"
            f"Joined ({len(state.participants)}/{state.players}): "
            f"{participants}"
        )
        if state.note is not None:
            text += f"\n{state.note}"
        return text
