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


class ScheduledEventRepository[ScheduledEvent, Key: Hashable](Protocol):
    async def get_scheduled_events(self) -> list[ScheduledEvent]: ...

    async def delete_scheduled_event(self, key: Key) -> None: ...

    async def upload_scheduled_event(self, event: ScheduledEvent) -> None: ...


class LFGRepository[LFGRequest, Key: Hashable](Protocol):
    async def get_LFG_requests(self) -> list[LFGRequest]: ...

    async def delete_LFG_requests(self, keys: Key | list[Key]) -> None: ...