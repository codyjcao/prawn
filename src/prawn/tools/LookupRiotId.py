#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("LookupRiotIdTool",)

from typing import Any

from prawn.primitives import LanguageModel
from prawn.repositories import RiotId


class LookupRiotIdTool(LanguageModel.Tool):
    def __init__(self, repository: RiotId.Repository):
        self.__repository = repository

    @property
    def name(self) -> str:
        return "lookup_riot_id"

    @property
    def description(self) -> str:
        return (
            "Retrieve the Riot username and tagline for the given member id."
        )

    @property
    def arguments(self) -> list[LanguageModel.Tool.Argument]:
        return [
            LanguageModel.Tool.Argument(
                name="discord_id",
                description="Discord user Snowflake ID",
                data_type=int,
                is_required=True
            ),
            LanguageModel.Tool.Argument(
                name="is_main",
                description="Filter for just their main account",
                data_type=bool,
                is_required=False
            )
        ]

    async def execute(self, args: dict[str, Any]) -> LanguageModel.Tool.Result:
        discord_id = args["discord_id"]
        is_main = args.get("is_main", False)

        if is_main:
            acc = await self.__repository.get_main_account_for_user(discord_id)
            if acc is None:
                return LanguageModel.Tool.Result(
                    text=f"{discord_id} does not have a main Riot account."
                )
            return LanguageModel.Tool.Result(
                text=f"User {discord_id}: {acc.name}#{acc.tagline}"
            )

        accs = await self.__repository.get_accounts_for_user(discord_id)
        if len(accs) > 0:
            return_string = ", ".join(f"{acc.name}#{acc.tagline}" 
                                      for acc in accs)
            return LanguageModel.Tool.Result(
                text=f"User {discord_id}: " + return_string
            )
        return LanguageModel.Tool.Result(
            text=f"User {discord_id} doesn't have any Riot accounts stored."
        )

    