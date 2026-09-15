#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import os

from dotenv import load_dotenv

import psycopg

from prawn.repositories import PostgresRiotIdRepository


async def main() -> None:
    load_dotenv()
    db_url = os.environ["SUPABASE_URL"]
    connection = psycopg.connect(db_url)
    repo = PostgresRiotIdRepository(connection=connection)

    accounts = await repo.get_accounts_for_user(674073504760463400)

    for account in accounts:
        print(f"{account.name} #{account.tagline}")


if __name__ == "__main__":
    asyncio.run(main())