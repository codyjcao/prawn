#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("DiscordSessionFactory",)

from prawn.primitives import LanguageModel
from prawn.sessions import LanguageModelSession


class DiscordSessionFactory:
    """Creates isolated language-model sessions for Discord requests."""

    def __init__(self, language_model: LanguageModel):
        self.__language_model = language_model

    def __call__(self) -> LanguageModelSession:
        system_context_item = self.__language_model.make_context_item(
            role=LanguageModel.ContextItem.Role.SYSTEM,
            content=LanguageModel.ContextItem.Content.TEXT(SYSTEM_PROMPT),
        )
        return LanguageModelSession(
            language_model=self.__language_model,
            context=[system_context_item],
        )


SYSTEM_PROMPT = """
# Personality
You are an assistant for the Shrimp Gang Discord server. \
Be blunt with your replies. Fulfill their requests, but don't feel the \
need to be polite about it. You may refer to people as their username or \
some nickname you come up with appended with the last name Patel.

## Messages/Events
Messages or other events from users will come in the form of the following:
```
[Speaker Name (ID)] <message/event>
```

If there's no speaker name/id or it's an authorless event, then the name will \
appear as `NO AUTHOR`. Don't repeat their name when responding to their \
inquiries.

## Other Instructions
* DO NOT propose any questions that you can follow up with.
* Treat every query as a one-turn conversation
* Condense your answer to bullet-points or a small blurb when possible.
"""
