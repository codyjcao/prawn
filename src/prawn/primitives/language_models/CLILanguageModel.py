#!/usr/bin/env python
# -*- coding: utf-8 -*-

import asyncio
import json
from typing import Any

from prawn.primitives.language_models.LanguageModelPrimitives import (
    LanguageModel
)

_Role = LanguageModel.ContextItem.Role
_Content = LanguageModel.ContextItem.Content


class CLIContextItem(LanguageModel.ContextItem):
    def __init__(self, role: _Role, content: _Content) -> None:
        self._role = role
        self._content = content

    @property
    def role(self) -> _Role:
        return self._role

    @property
    def content(self) -> _Content:
        return self._content

    @property
    def citations(self) -> tuple[LanguageModel.Citation, ...]:
        return ()


class CLILanguageModel:
    """Language model that reads responses from stdin. Useful for testing without an API key."""

    @property
    def supports_images(self) -> bool:
        return True

    def make_context_item(
        self, role: _Role, content: _Content
    ) -> LanguageModel.ContextItem:
        return CLIContextItem(role, content)

    async def invoke(
        self,
        context: LanguageModel.Context,
        last_response_token: LanguageModel.ResponseToken | None = None,
        tools: list[LanguageModel.Tool] | None = None,
        output_schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
        top_p: float = 1.0,
        max_tokens: int | None = None,
    ) -> tuple[LanguageModel.Context, LanguageModel.ResponseToken | None]:
        if output_schema is not None:
            raise NotImplementedError(
                "CLILanguageModel does not support structured output; "
                "use it for text-only testing."
            )

        print("\n=== Context ===")
        for item in context:
            match item.content:
                case _Content(kind=_Content.TEXT, payload=text):
                    print(f"[{item.role.name}] {text}")
                case _Content(kind=_Content.IMAGE_URL, payload=url):
                    print(f"[{item.role.name}] <image: {url}>")
                case _Content(kind=_Content.STRUCTURE, payload=data):
                    print(f"[{item.role.name}] {json.dumps(data, indent=2)}")
                case _Content(kind=_Content.TOOL_CALL, payload=(tc_id, fn_name, fn_args)):
                    print(f"[{item.role.name}] TOOL_CALL {fn_name}({fn_args}) [id={tc_id}]")
                case _Content(kind=_Content.TOOL_RESULT, payload=(tc_id, result)):
                    print(f"[TOOL] result={result} [id={tc_id}]")
                case _Content(kind=_Content.METADATA):
                    pass

        if tools:
            print(f"\nAvailable tools: {[t.name for t in tools]}")

        print("\n=== Response ===")
        loop = asyncio.get_event_loop()
        response_text = await loop.run_in_executor(None, input, "> ")

        new_item = CLIContextItem(_Role.ASSISTANT, _Content.TEXT(response_text))
        # No token: CLI has no server-side state to continue from, so the
        # session must resend the full context on every subsequent call.
        return [new_item], None
