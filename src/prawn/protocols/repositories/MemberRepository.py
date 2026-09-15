#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Member",)

from typing import Protocol, NamedTuple


class Member(NamedTuple):
    class Repository(Protocol):
        async def upsert_member(
            self, id: int, username: str, display_name: str | None,
        ) -> None:
            ...

        async def load_members(self) -> tuple[Member, ...]: ...

        async def remove_member(self, id: int) -> None: ...

    id: int
    username: str
    display_name: str | None 