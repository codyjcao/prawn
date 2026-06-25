#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.protocols import EventHandler
from prawn.primitives import LanguageModel
from prawn.sessions import LanguageModelSession

from .DiscordEvent import DiscordEvent

class DiscordEventHandler(EventHandler[DiscordEvent]):
    def __init__(self, language_model: LanguageModel):
        self.__session = LanguageModelSession(language_model=language_model)

    async def handle(self, event: DiscordEvent) -> DiscordEvent | None:
        match event._backing_item.Kind:
            case event.BackingItem.MESSAGE_SEND:
                return None
            case event.BackingItem.MESSAGE_CREATE:
                return await self.__handle_message_create(event.data)
            case _:
                # Log something here?
                return None
            
    
    async def __handle_message_create(
        self, 
        data: DiscordEvent.Data
    ) ->  DiscordEvent:
        ...