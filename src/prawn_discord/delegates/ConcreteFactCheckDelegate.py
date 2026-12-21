#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("ConcreteFactCheckDelegate",)

import logging

from prawn.protocols import Replyable
from prawn.util import chunk_message
from prawn_discord.DiscordEvent import Author, FactCheck
from prawn_discord.DiscordQueuedEventHandler import DiscordQueuedEventHandler
from prawn_discord.sessions.FactCheckSession import (
    FactCheckResult,
    FactCheckSession,
)

logger = logging.getLogger(__name__)


class ConcreteFactCheckDelegate(DiscordQueuedEventHandler.FactCheckDelegate):
    def __init__(self, session: FactCheckSession):
        self.__session = session

    async def fact_check(
        self,
        requester: Author,
        request: FactCheck.Request,
        reply_target: Replyable,
    ) -> None:
        result = await self.__session.check(request)
        for message in chunk_message(self.__format_result(result)):
            await reply_target.reply(message)
        logger.info(
            "Completed fact check message_id=%d requester_id=%d",
            request.message_id,
            requester.id,
        )

    @staticmethod
    def __format_result(result: FactCheckResult) -> str:
        lines = [f"Fact check: {result.message_url}"]
        if result.claim is not None:
            lines.append(f"Claim: {result.claim}")

        if result.verdict is not None:
            lines.append(f"Verdict: {result.verdict.name.title()}")
        else:
            lines.append(f"Status: {result.status.value.replace('_', ' ')}")

        lines.append(result.explanation)
        if result.citations:
            lines.append("Sources:")
            lines.extend(
                f"- [{citation.title or citation.url}]({citation.url})"
                for citation in result.citations
            )
        return "\n".join(lines)
