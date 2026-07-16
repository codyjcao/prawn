#!/usr/bin/env python
# -*- coding: utf-8 -*-

from prawn.primitives import LanguageModel, EventHandler
from prawn.sessions import LanguageModelSession

from .tools import StubResearchTool, FetchMessageHistoryTool
from .DiscordEvent import (
    DiscordEvent,
    DiscordOutboundPayload,
    InteractionReplyPayload,
)


class DiscordEventHandler(EventHandler[DiscordEvent]):
    STUB_RESEARCH_TOOL = StubResearchTool()

    def __init__(self, language_model: LanguageModel):
        self.__language_model = language_model
        self.__sessions: dict[int, LanguageModelSession] = {}

    def __session_for_channel(self, channel_id: int) -> LanguageModelSession:
        session = self.__sessions.get(channel_id)
        if session is None:
            system_context_item = self.__language_model.make_context_item(
                role=LanguageModel.ContextItem.Role.SYSTEM,
                content=LanguageModel.ContextItem.Content.TEXT(SYSTEM_PROMPT)
            )
            session = LanguageModelSession(
                language_model=self.__language_model,
                context=[system_context_item],
            )
            self.__sessions[channel_id] = session
        return session

    async def handle(self, event: DiscordEvent) -> DiscordEvent | None:
        match event._backing_item.kind:
            case (event.BackingItem.MESSAGE_SEND
                  | event.BackingItem.INTERACTION_REPLY):
                return None
            case event.BackingItem.MESSAGE_CREATE:
                return await self.__handle_message_create(event)
            case event.BackingItem.RESEARCH_COMMAND:
                return await self.__handle_research_command(event)
            case event.BackingItem.SUMMARIZE_COMMAND:
                return await self.__handle_summarize_command(event)
            case _:
                # log
                return None

    async def __handle_message_create(
        self,
        event: DiscordEvent,
    ) -> DiscordEvent:
        data = event.data
        session = self.__session_for_channel(event.channel_id)
        speaker = data.author_name or data.author_id or "`NO AUTHOR`"
        match data.content:
            case DiscordEvent.Data.Content(
                case=DiscordEvent.Data.Content.TEXT, item=text
            ):
                await session.input(f"[{speaker}] {text}")
            case _:
                raise ValueError(
                    f"Content is of wrong type: {data.content.case.name}"
                )
        response_text = await session.respond()

        message = event._backing_item.item
        return DiscordEvent(
            DiscordEvent.BackingItem.MESSAGE_SEND(
                DiscordOutboundPayload(
                    channel_id=event.channel_id,
                    text=response_text,
                    reply_to_message_id=message.id,
                )
            )
        )

    async def __handle_research_command(
        self,
        event: DiscordEvent,
    ) -> DiscordEvent:
        data = event.data
        session = self.__session_for_channel(event.channel_id)
        speaker = data.author_name or data.author_id or "`NO AUTHOR`"
        match data.content:
            case DiscordEvent.Data.Content(
                case=DiscordEvent.Data.Content.QUERY, item=query
            ):
                await session.input(f"[{speaker}] {query}")
            case _:
                raise ValueError(
                    f"Content is of wrong type: {data.content.case.name}"
                )
        response_text = await session.respond(tools=[self.STUB_RESEARCH_TOOL])

        interaction = event._backing_item.item.interaction
        return DiscordEvent(
            DiscordEvent.BackingItem.INTERACTION_REPLY(
                InteractionReplyPayload(
                    interaction=interaction, text=response_text
                )
            )
        )

    async def __handle_summarize_command(
        self,
        event: DiscordEvent,
    ) -> DiscordEvent:
        interaction = event._backing_item.item.interaction

        # discord.py can hand back a None channel at runtime (only
        # populated if resolvable from cache/payload) - guard before any
        # LLM/tool work.
        if interaction.channel is None:
            return DiscordEvent(
                DiscordEvent.BackingItem.INTERACTION_REPLY(
                    InteractionReplyPayload(
                        interaction=interaction,
                        text=(
                            "Couldn't find this channel's history to "
                            "summarize."
                        ),
                    )
                )
            )

        data = event.data
        session = self.__session_for_channel(event.channel_id)
        speaker = data.author_name or data.author_id or "`NO AUTHOR`"
        # Constructed per-invocation, not a shared singleton like
        # STUB_RESEARCH_TOOL, since each invocation has a different
        # channel.
        match data.content:
            case DiscordEvent.Data.Content(
                case=DiscordEvent.Data.Content.TIMEFRAME,
                item=timeframe
            ):
                pass
            case _:
                raise ValueError(
                    f"Content is of wrong type: {data.content.case.name}"
                )

        history_tool = FetchMessageHistoryTool(channel=interaction.channel)
        timeframe = timeframe or (
            "not specified - use your judgment, default to the last "
            "hour or so"
        )

        await session.input(
            f"[{speaker}] Summarize recent activity in this channel. "
            f"Requested timeframe: {timeframe}. Call fetch_message_history "
            "with a duration/unit matching that timeframe, then summarize "
            "the messages: main topics, decisions, and any open "
            "questions. Keep it short."
        )
        response_text = await session.respond(tools=[history_tool])

        return DiscordEvent(
            DiscordEvent.BackingItem.INTERACTION_REPLY(
                InteractionReplyPayload(
                    interaction=interaction, text=response_text
                )
            )
        )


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