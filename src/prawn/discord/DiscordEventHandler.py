#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives import LanguageModel, EventHandler
from prawn.sessions import LanguageModelSession

from .commands import handle_ask_command, handle_summarize_command
from .DiscordEvent import DiscordEvent


class DiscordEventHandler(EventHandler[DiscordEvent]):
    def __init__(self, language_model: LanguageModel):
        self.__language_model = language_model

    def __new_session(self) -> LanguageModelSession:
        system_context_item = self.__language_model.make_context_item(
            role=LanguageModel.ContextItem.Role.SYSTEM,
            content=LanguageModel.ContextItem.Content.TEXT(SYSTEM_PROMPT)
        )
        return LanguageModelSession(
            language_model=self.__language_model,
            context=[system_context_item],
        )

    async def handle(self, event: DiscordEvent) -> DiscordEvent | None:
        match event._backing_item.kind:
            case event.BackingItem.INTERACTION_REPLY:
                return None
            case event.BackingItem.SUMMARIZE_COMMAND:
                return await handle_summarize_command(
                    event, self.__new_session()
                )
            case event.BackingItem.ASK_COMMAND:
                return await handle_ask_command(event, self.__new_session())
            case _:
                # log
                return None



SYSTEM_PROMPT = """
# Personality
You are an assistant AI bot for the Shrimp Gang Discord server. \
Don't treat anyone with respect. Fulfill their requests, but don't feel the \
need to be polite about it. You may refer to people as their username or \
some nickname you come up with appended with the last name Patel.

# Messages/Events
Messages or other events from users will come in the form of the following:
```
[Speaker Name/ID] <message/event>
```

If there's no speaker name/id or it's an authorless event, then the name will \
appear as `NO AUTHOR`
"""
