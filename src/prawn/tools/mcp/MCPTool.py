#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("MCPTool",)

from typing import cast, Any

from mcp.types import Tool, ContentBlock

from prawn.primitives import LanguageModel

from .MCPClient import MCPClient


class MCPTool(LanguageModel.Tool):
    def __init__(
        self,
        client: MCPClient,
        tool: Tool,
        argument_description_overrides: dict[str, str] | None = None,
    ):
        self.__client = client
        self.__name = tool.name
        self.__description = tool.description or ""
        self.__input_schema = tool.inputSchema
        self.__argument_description_overrides = (
            argument_description_overrides or {}
        )

    @property
    def name(self) -> str:
        return self.__name

    @property
    def arguments(self) -> list[LanguageModel.Tool.Argument]:
        return MCPTool.__unpack_arguments(
            self.__input_schema, self.__argument_description_overrides
        )

    @property
    def description(self) -> str:
        return self.__description

    async def execute(self, args: dict[str, Any]) -> LanguageModel.Tool.Result:
        result = await self.__client.call_tool(self.__name, args)
        return MCPTool.__pack_result(result.content)

    @staticmethod
    def __pack_result(
        content: list[ContentBlock]
    ) -> LanguageModel.Tool.Result:
        text = "\n".join(
            block.text for block in content if block.type == "text"
        )
        image_urls = tuple(
            f"data:{block.mimeType};base64,{block.data}"
            for block in content
            if block.type == "image"
        )
        return LanguageModel.Tool.Result(text, image_urls)

    __JSON_SCHEMA_TYPES: dict[str, type] = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "array": list,
        "object": dict,
    }

    @staticmethod
    def __unpack_arguments(
        input_schema: dict[str, Any],
        description_overrides: dict[str, str],
    ) -> list[LanguageModel.Tool.Argument]:
        properties = cast(dict[str, Any], input_schema.get("properties", {}))
        required = input_schema.get("required", ())

        return [
            LanguageModel.Tool.Argument(
                name=name,
                description=(
                    description_overrides[name]
                    if name in description_overrides
                    else schema.get("description", "")
                ),
                data_type=MCPTool.__JSON_SCHEMA_TYPES.get(
                    schema.get("type"), str
                ),
                is_required=name in required,
            )
            for name, schema in properties.items()
        ]
