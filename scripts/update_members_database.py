#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import os

import requests

from dotenv import load_dotenv

import psycopg

from prawn.discord.repositories import PostgresBackedMemberRepository


async def upsert() -> None:
    guild_id = os.environ["DISCORD_GUILD_ID"]
    bot_token = os.environ["DISCORD_BOT_TOKEN"]
    params = {"limit": 1000}
    headers = {"Authorization": f"Bot {bot_token}"}

    db_url = os.environ["SUPABASE_URL"]

    connection = psycopg.connect(db_url)
    
    member_repo = PostgresBackedMemberRepository(connection=connection)

    url = f"https://discord.com/api/v10/guilds/{guild_id}/members"
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()

    raw_member_list = response.json()
    for raw_member in raw_member_list:
        user_info = raw_member["user"]
        if user_info.get("bot", False):
            continue

        display_name = user_info["global_name"]
        id = user_info["id"]
        username = user_info["username"]
        print(f"Uploading for {display_name}")
        await member_repo.upsert_member(id, username, display_name)
        print("Successfully uploaded")


if __name__ == "__main__":
    load_dotenv()
    asyncio.run(upsert())