#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("PostgresRiotIdRepository",)

import logging

import psycopg

from .RiotIdRepository import RiotId

logger = logging.getLogger(__name__)


class PostgresRiotIdRepository(RiotId.Repository):
    def __init__(self, connection: psycopg.Connection):
        self.__connection = connection
    
    async def get_accounts_for_user(self, id: int) -> tuple[RiotId, ...]:
        query="""
        SELECT name, tagline, is_main_account
        FROM riot_ids
        WHERE discord_id=%s
        """

        with self.__connection.cursor() as cur:
            cur.execute(query, (id,))
            rows = cur.fetchall()

        riot_ids = []
        for name, tagline, is_main in rows:
            riot_ids.append(RiotId(name, tagline, is_main))

        return tuple(riot_ids)

    async def get_main_account_for_user(self, id: int) -> RiotId | None:
        query="""
        SELECT name, tagline, is_main_account
        FROM riot_ids
        WHERE discord_id=%s AND is_main_account
        """
        with self.__connection.cursor() as cur:
            cur.execute(query, (id,))
            row = cur.fetchone()

        if row is None:
            return row

        return RiotId(row[0], row[1], row[2])

    async def get_main_accounts_for_users(
        self, ids: list[int]
    ) -> tuple[RiotId]:
        ids_to_string = f"({",".join(str(id) for id in ids)})"

        query = """
        SELECT name, tagline, is_main_account
        FROM riot_ids
        WHERE discord_id IN %s AND is_main_account
        """
        with self.__connection.cursor() as cur:
            cur.execute(query, (ids_to_string,))
            rows = cur.fetchall()

        riot_ids = []
        for name, tagline, is_main in rows:
            riot_ids.append(RiotId(name, tagline, is_main))

        return tuple(riot_ids)

    async def upsert_id(self, id: int, riot_id: RiotId) -> None:
        query = """
        INSERT INTO riot_ids (discord_id, name, tagline, is_main_account)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (discord_id, name, tagline)
        DO NOTHING
        """
        with self.__connection.cursor() as cur:
            cur.execute(query, (id, *riot_id))

        self.__connection.commit()