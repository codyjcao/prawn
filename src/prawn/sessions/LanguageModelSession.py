#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("LanguageModelSession",)

import logging
from typing import Any, Type, AsyncIterable, Awaitable, Callable, Protocol, Self
from asyncio import Lock

from pydantic import BaseModel

from prawn.util import PydanticBackedJSONSchema
from prawn.primitives import LanguageModel
from prawn.protocols import JSONSchema

logger = logging.getLogger(__name__)


class LanguageModelSession:
    class Factory(Protocol):
        def __call__(self) -> "LanguageModelSession": ...

    def __init__(
        self, 
        language_model: LanguageModel, 
        context: LanguageModel.Context | None = None,
        last_response_token: LanguageModel.ResponseToken | None = None,
    ):
        self.__language_model = language_model

        self.__context = context or []
        self.__input_buffer: LanguageModel.Context = []
        self.__last_response_token = last_response_token

        self.__context_lock = Lock()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type, exc, tb):
        pass

    @property
    def context(self) -> LanguageModel.Context:
        return self.__context + self.__input_buffer
    
    @property
    def last_response_token(self) -> LanguageModel.ResponseToken | None:
        return self.__last_response_token

    def branch(self) -> 'LanguageModelSession':
        return LanguageModelSession(
            self.__language_model, 
            self.context,
            self.last_response_token
        )
    
    async def input(
        self,
        *messages: str,
        role: LanguageModel.ContextItem.Role =
        LanguageModel.ContextItem.Role.USER
    ):
        async with self.__context_lock:
            message = "\n".join(messages)
            self.__input_buffer.append(
                self.__language_model.make_context_item(
                    role,
                    LanguageModel.ContextItem.Content.TEXT(message)
                )
            )

    async def input_image_url(
        self,
        url: str,
        role: LanguageModel.ContextItem.Role =
        LanguageModel.ContextItem.Role.USER
    ):
        async with self.__context_lock:
            self.__input_buffer.append(
                self.__language_model.make_context_item(
                    role,
                    LanguageModel.ContextItem.Content.IMAGE_URL(url)
                )
            )

    async def respond(
        self,
        tool_caller: LanguageModel.Tool.Executor | None = None,
        tools: list[LanguageModel.Tool] | None = None,
        max_iterations: int = 10,
    ) -> LanguageModel.Response:
        async with self.__context_lock:
            last_token = self.__last_response_token

            next_context: LanguageModel.Context = self.__input_buffer
            if last_token is None:
                next_context = self.__context + next_context

            all_new_items: LanguageModel.Context = []
            text_output: str | None = None
            citations: dict[str, LanguageModel.Citation] = {}

            for _ in range(max_iterations):
                response, last_token = await self.__language_model.invoke(
                    context=next_context,
                    last_response_token=last_token,
                    tools=tools,
                )

                tool_results: LanguageModel.Context = []
                for item in response:
                    for citation in item.citations:
                        citations.setdefault(citation.url, citation)
                    match item.content:
                        case LanguageModel.ContextItem.Content(
                            kind=LanguageModel.ContextItem.Content.TOOL_CALL,
                            payload=(call_id, name, args),
                        ):
                            if tool_caller is None:
                                raise ValueError(
                                    f"Model called tool {name!r} but no "
                                    "tool_caller was provided"
                                )
                            logger.info("Calling tool %s", name)
                            logger.debug(
                                "Tool call arguments tool=%s args=%r",
                                name,
                                args,
                            )
                            try:
                                result = await tool_caller(name, args)
                            except Exception:
                                logger.exception(
                                    "Tool %s raised", name
                                )
                                raise
                            logger.debug(
                                "Tool %s returned %r", name, result
                            )
                            if not self.__language_model.supports_images:
                                result = LanguageModel.Tool.Result(
                                    result.text
                                )
                            tool_results.append(
                                self.__language_model.make_context_item(
                                    role=LanguageModel.ContextItem.Role.TOOL,
                                    content=LanguageModel.ContextItem.Content.
                                    TOOL_RESULT(
                                        (call_id, result)
                                    ),
                                )
                            )
                        case LanguageModel.ContextItem.Content(
                            kind=LanguageModel.ContextItem.Content.TEXT,
                            payload=text,
                        ):
                            text_output = text
                        case LanguageModel.ContextItem.Content(
                            kind=LanguageModel.ContextItem.Content.METADATA
                        ):
                            pass
                        case _:
                            raise ValueError(
                                f"Unexpected content in respond(): {item.
                                                                    content}"
                            )

                all_new_items.extend(response)
                all_new_items.extend(tool_results)

                if text_output is not None:
                    break

                if not tool_results:
                    raise ValueError(
                        "Model produced neither text nor tool calls"
                    )

                next_context = (
                    tool_results
                    if last_token is not None
                    else self.__context + self.__input_buffer + all_new_items
                )
            else:
                raise RuntimeError(
                    f"Agentic loop did not terminate within {max_iterations} \
iterations"
                )

            self.__context.extend(self.__input_buffer)
            self.__context.extend(all_new_items)
            self.__last_response_token = last_token
            self.__input_buffer = []

            return LanguageModel.Response(
                text=text_output,
                citations=tuple(citations.values()),
            )

    async def output[T](self, output_type: Type[T]) -> T:
        if (isinstance(output_type, type) 
            and issubclass(output_type, BaseModel)):
            json_schema = PydanticBackedJSONSchema.from_base_model(
                output_type
            )
        else:
            json_schema = PydanticBackedJSONSchema.adapted_for_type(
                output_type
            )

        async with self.__context_lock:
            input_items = self.__input_buffer
            last_token = self.__last_response_token

            new_input_items: LanguageModel.Context
            # If the last response token is null, we're likely using an LLM
            # service that doesn't support referencing previous responses
            # so we must dump the entire context into the input
            if last_token is None:
                new_input_items = self.__context + input_items
            else:
                new_input_items = input_items

            structured_output = None
            async def structure_handler(structure: T):
                nonlocal structured_output
                structured_output = structure

            response, token = await self.invoke(
                self.__language_model,
                new_input_items,
                last_token,
                None,
                json_schema,
                structure_handler=structure_handler
            )

            if structured_output is None:
                raise ValueError(f"{output_type} was not generated")

            self.__context.extend(input_items)
            self.__context.extend(response)
            self.__last_response_token = token
            self.__input_buffer = []

            return structured_output

    async def outputs[T](
        self, output_type: Type[T], max_iterations: int | None = None
    ) -> AsyncIterable[T]:
        iterations = 0
        while max_iterations is None or iterations < max_iterations:
            yield await self.output(output_type)
            iterations += 1

    @staticmethod
    async def invoke(
        language_model: LanguageModel,
        context: list[LanguageModel.ContextItem],
        last_response_token: LanguageModel.ResponseToken | None,
        tools: list[LanguageModel.Tool] | None = None,
        output_schema: JSONSchema | None = None,
        tool_caller: Callable[[str, str, dict[str, Any]],
                              Awaitable[None]] | None = None,
        message_handler: Callable[[str], Awaitable[None]] | None = None,
        structure_handler: Callable[[Any], Awaitable[None]] | None = None,
    ) -> tuple[LanguageModel.Context, LanguageModel.ResponseToken | None]:
        response, token = await language_model.invoke(
            context=context,
            last_response_token=last_response_token,
            tools=tools,
            output_schema=(output_schema.json_schema()
                           if output_schema is not None else None)
        )

        for item in response:
            match item.content:
                case LanguageModel.ContextItem.Content(
                    kind=LanguageModel.ContextItem.Content.TOOL_CALL,
                    payload=(_id, name, args),
                ):
                    if tool_caller is not None:
                        logger.debug(
                            "Tool call arguments tool=%s args=%r",
                            name,
                            args,
                        )
                        await tool_caller(_id, name, args)
                case LanguageModel.ContextItem.Content(
                    kind=LanguageModel.ContextItem.Content.TEXT, 
                    payload=message
                ):
                    if message_handler is not None:
                        await message_handler(message)
                case LanguageModel.ContextItem.Content(
                    kind=LanguageModel.ContextItem.Content.STRUCTURE,
                    payload=structure,
                ):
                    if output_schema is None:
                        raise ValueError

                    validated = output_schema.validate_against_schema(
                        structure
                    )

                    if structure_handler is not None:
                        await structure_handler(validated)
                case LanguageModel.ContextItem.Content(
                    kind=LanguageModel.ContextItem.Content.METADATA
                ):
                    continue
                case _:
                    raise ValueError(f"Invalid item {item}")

        return response, token
