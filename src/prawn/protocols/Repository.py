#!/usr/bin/env python
# -*- coding: utf-8 -*-


from typing import Protocol, NamedTuple, Hashable


class UserInfo(NamedTuple):
    snowflake_id: int
    username: str
    guild_id: int
    display_name: str | None
    description: str | None


class UserRepository(Protocol):
    async def get_user_info(self, username: str) -> UserInfo | None: ...

    async def upload_new_user(self, user_info: UserInfo) -> None: ...

    async def get_user_description(self, username: str) -> str | None: ...


class PendingEventRepository[PendingEvent, Key: Hashable](Protocol):
    async def get_pending_events(self) -> list[PendingEvent]: ...

    async def delete_pending_event(self, key: Key) -> None: ...

    async def upload_pending_event(self, event: PendingEvent) -> None: ...
