#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("RiotId",)

from typing import NamedTuple, Protocol


class RiotId(NamedTuple):
    class Repository(Protocol):
        async def get_accounts_for_user(self, id: int) -> tuple[RiotId, ...]:
            ...

        async def get_main_account_for_user(self, id: int) -> RiotId | None:
            ...

        async def get_main_accounts_for_users(
            self, ids: list[int]
        ) -> tuple[RiotId, ...]:
            ...

        async def upsert_id(self, id: int, riot_id: RiotId) -> None: ...

    name: str
    tagline: str
    is_main: bool