#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import (
    Protocol, NamedTuple, Type, Any, Awaitable, Callable, runtime_checkable
)
from enum import Enum, auto
from tagged_enum import TaggedEnum


class LanguageModelType(Enum):
    GPT_5_4 = auto()
    GPT_5_4_MINI = auto()
    GEMMA_4_26B_A4B = auto()

    # for testing
    CLI = auto()


class ToolResult(NamedTuple):
    text: str
    image_urls: tuple[str, ...] = ()


class Citation(NamedTuple):
    url: str
    title: str | None = None
    excerpt: str | None = None


class LanguageModelResponse(NamedTuple):
    text: str
    citations: tuple[Citation, ...] = ()


class LanguageModel(Protocol):
    Citation = Citation
    Response = LanguageModelResponse

    @runtime_checkable
    class Tool(Protocol):
        class Argument(NamedTuple):
            name: str
            description: str
            data_type: Type[Any]
            is_required: bool

        Result = ToolResult

        Executor = Callable[[str, dict[str, Any]], Awaitable[Result]]

        @property
        def name(self) -> str: ...

        @property
        def description(self) -> str: ...

        @property
        def arguments(self) -> list[Argument]: ...

    class ContextItem(Protocol):
        class Role(Enum):
            TOOL = auto()
            SYSTEM = auto()
            USER = auto()
            ASSISTANT = auto()

        class Content(TaggedEnum):
            TEXT = str
            IMAGE_URL = str
            STRUCTURE = dict[str, Any]
            TOOL_CALL = tuple[str, str, dict[str, Any]]  # (id, fn_name, args)
            TOOL_RESULT = tuple[str, ToolResult]         # (id, Tool.Result)
            METADATA = None

        @property
        def role(self) -> Role: ...

        @property
        def content(self) -> Content: ...

        @property
        def citations(self) -> tuple[Citation, ...]: ...

    Context = list[ContextItem]

    class ResponseToken(Protocol):
        pass

    @property
    def supports_images(self) -> bool: ...

    def make_context_item(
        self, role: ContextItem.Role, content: ContextItem.Content
    ) -> ContextItem: ...

    # Returns (new_items, token). The caller is responsible for appending
    # new_items to the existing context to maintain conversation history.
    async def invoke(
        self,
        context: Context,
        last_response_token: ResponseToken | None = None,
        tools: list[Tool] | None = None,
        output_schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
        top_p: float = 1.0,
        max_tokens: int | None = None,
    ) -> tuple[Context, ResponseToken | None]: ...


class LanguageModelPrimitives(Protocol):
    def make_language_model(
        self, model_type: LanguageModelType
    ) -> LanguageModel: ...
