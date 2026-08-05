#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("LFGTracker", "LFGParty")

import random
from dataclasses import dataclass, field


@dataclass(frozen=True)
class LFGParty:
    channel_id: int
    game: str
    participants: tuple[int, ...]


@dataclass
class _LFGState:
    game: str
    players: int
    note: str | None
    channel_id: int
    participants: set[int] = field(default_factory=set)


class LFGTracker:
    """Tracks in-flight LFG posts and who's reacted to them. Purely
    in-process memory - lost on restart, same limitation as pending
    reminders."""

    def __init__(self) -> None:
        self.__active: dict[int, _LFGState] = {}

    def create(
        self,
        message_id: int,
        game: str,
        players: int,
        note: str | None,
        channel_id: int,
    ) -> None:
        self.__active[message_id] = _LFGState(
            game=game, players=players, note=note, channel_id=channel_id,
        )

    def react(self, message_id: int, user_id: int) -> LFGParty | None:
        state = self.__active.get(message_id)
        if state is None:
            return None  # not an LFG post we're tracking

        state.participants.add(user_id)
        if len(state.participants) < state.players:
            return None  # tracked, but not full yet

        del self.__active[message_id]
        party = random.sample(sorted(state.participants), state.players)
        return LFGParty(
            channel_id=state.channel_id,
            game=state.game,
            participants=tuple(party),
        )

    def expire(self, message_id: int) -> LFGParty | None:
        state = self.__active.pop(message_id, None)
        if state is None:
            return None
        return LFGParty(
            channel_id=state.channel_id,
            game=state.game,
            participants=tuple(state.participants),
        )
