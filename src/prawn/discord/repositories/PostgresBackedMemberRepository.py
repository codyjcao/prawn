#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PostgresBackedMemberRepository",)

import logging

import psycopg

from prawn.protocols import Member

logger = logging.getLogger(__name__)


class PostgresBackedMemberRepository(Member.Repository):
    def __init__(self, connection: psycopg.Connection):
        self.__connection = connection

    async def upsert_member(
        self, 
        id: int, 
        username: str, 
        display_name: str | None
    ) -> None:
        query = """
        INSERT INTO members_list (snowflake_id, username, display_name)
        VALUES (%s, %s, %s)
        ON CONFLICT (snowflake_id)
        DO UPDATE SET username=EXCLUDED.username,
        display_name=EXCLUDED.display_name
        """
        data = (id, username, display_name if display_name else username)
        with self.__connection.cursor() as cur:
            cur.execute(query, data)

        self.__connection.commit()

    async def load_members(self) -> tuple[Member, ...]:
        query = """
        SELECT snowflake_id as id, username, display_name
        FROM members_list
        """
        with self.__connection.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

        member_list: list[Member] = []
        for id, username, display_name in rows:
            member_list.append(Member(id, username, display_name))

        return tuple(Member(id, username, display_name) 
                     for (id, username, display_name) in rows)

    async def remove_member(self, id: int) -> None:
        query = """
        DELETE FROM members_list
        WHERE id = %s
        """
        with self.__connection.cursor() as cur:
            cur.execute(query, (id,))

        self.__connection.commit()

