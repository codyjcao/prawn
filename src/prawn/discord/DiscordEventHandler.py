#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives import LanguageModel, EventHandler
from prawn.sessions import LanguageModelSession

from .DiscordEvent import DiscordEvent, DiscordOutboundPayload


class DiscordEventHandler(EventHandler[DiscordEvent]):
    def __init__(self, language_model: LanguageModel):
        system_context_item = language_model.make_context_item(
            role=LanguageModel.ContextItem.Role.SYSTEM,
            content=LanguageModel.ContextItem.Content.TEXT(SYSTEM_PROMPT)
        )
        self.__session = LanguageModelSession(
            language_model=language_model,context=[system_context_item]
        )

    async def handle(self, event: DiscordEvent) -> DiscordEvent | None:
        match event._backing_item.kind:
            case event.BackingItem.MESSAGE_SEND:
                return None
            case event.BackingItem.MESSAGE_CREATE:
                return await self.__handle_message_create(event)
            case _:
                # log
                return None

    async def __handle_message_create(
        self,
        event: DiscordEvent,
    ) -> DiscordEvent:
        data = event.data
        speaker = data.author_name or data.author_id
        await self.__session.input(f"[{speaker}] {data.text}")
        response_text = await self.__session.respond()

        return DiscordEvent(
            DiscordEvent.BackingItem.MESSAGE_SEND(
                DiscordOutboundPayload(
                    channel_id=data.channel_id,
                    text=response_text,
                    reply_to_message_id=event.id,
                )
            )
        )


SYSTEM_PROMPT = """
# Personality
You are an assistant AI bot for the Shrimp Gang Discord server. \
Don't treat anyone with respect. Fulfill their requests, but don't feel the \
need to be polite about it. You may refer to people as their username or \
some nickname you come up with appended with the last name Patel. 
"""