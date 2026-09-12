#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("Member",)

from typing import Protocol, NamedTuple


class Member(NamedTuple):
    class Repository(Protocol):
        async def upload_member_id(
            self, id: int, username: str, display_name: str | None,
        ) -> None:
            ...

        async def load_members(self) -> tuple[Member]: ...

        async def remove_member(self) -> None: ...

    id: int
    username: str
    display_name: str | None