#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Any, Literal, Annotated, NamedTuple, cast
from dataclasses import dataclass
from enum import Enum
import json
from tagged_enum import TaggedEnum

from pydantic import (
    PlainSerializer,
    TypeAdapter,
    BaseModel,
    Field,
)
from openai import AsyncOpenAI, omit
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseFunctionWebSearch,
    ResponseReasoningItem,
    ResponseOutputMessage,
    Response,
)

from .LanguageModelPrimitives import LanguageModelType, LanguageModel

"""
NOTE:
The official OpenAI Python SDK and REST API documentation can be
ambiguous regarding the exact structure and nullability of nested
response objects (particularly in tool-calling and structure output).

To ensure strict type safety, runtime validation, and IDE autocompletion
across the codebase, we've formalized these structures into
explicit Pydantic models. These models represent our explicit assumptions
about the structure of API objects. (While there _are_ concrete types exported
in `openai.types`, they are a cumbersome to hold and lack customizability.)

These models serve to:
1. Validate incoming API payloads against our internal assumptions.
2. Bridge the gap where official type hints are overly permissive or missing.
3. Provide a stable interface for downstream logic, shielding us from
   upstream 'drift' in undocumented API fields.
"""


class OpenAIOutputSchema(BaseModel):
    type: Literal["json_schema"] = "json_schema"
    name: str
    custom_schema: dict[str, Any] = Field(alias="schema")
    strict: bool = True


class OpenAITextConfig(BaseModel):
    format: OpenAIOutputSchema | None = None


class OpenAIRole(str, Enum):
    SYSTEM = "system"
    ASSISTANT = "assistant"
    USER = "user"
    TOOL = "tool"


class OpenAIResponsesContentPart:
    @dataclass
    class Text:
        text: str
        type: Literal["input_text"] = "input_text"

    @dataclass
    class Image:
        image_url: str
        type: Literal["input_image"] = "input_image"


class OpenAIResponsesInputMessage(BaseModel):
    type: Literal["message"] = "message"
    role: Annotated[
        OpenAIRole, PlainSerializer(lambda v: v.value, return_type=str)
    ]
    content: list[
        OpenAIResponsesContentPart.Text | OpenAIResponsesContentPart.Image
    ]


class OpenAIResponsesTool(BaseModel):
    class Parameters(BaseModel):
        type: Literal["object"] = "object"
        properties: dict[str, dict[str, Any]]
        required: list[str] | None = None

    type: Literal["function"] = "function"
    name: str
    description: str
    parameters: Parameters


class OpenAIResponsesToolResult(BaseModel):
    type: Literal["function_call_output"] = "function_call_output"
    call_id: str
    output: (
        str
        | list[
            OpenAIResponsesContentPart.Text
            | OpenAIResponsesContentPart.Image
        ]
    )


class OpenAIResponseToken(NamedTuple):
    id: str | None = None


class OpenAILanguageModel(LanguageModel):
    def __init__(
        self,
        model_type: LanguageModelType,
        api_key: str,
        enable_web_search: bool = True,
    ):
        self._model_type = model_type
        base_url = self._base_url_for_model(model_type)
        self._client = (
            AsyncOpenAI(api_key=api_key)
            if base_url is None
            else AsyncOpenAI(api_key=api_key, base_url=base_url)
        )
        self._enable_web_search = enable_web_search

    def make_context_item(
        self,
        role: LanguageModel.ContextItem.Role,
        content: LanguageModel.ContextItem.Content,
    ) -> LanguageModel.ContextItem:
        return OpenAIContextItem(
            role, OpenAIContextItem.BackingItem.CUSTOM(content)
        )

    async def invoke(
        self,
        context: LanguageModel.Context,
        last_response_token: LanguageModel.ResponseToken | None = None,
        tools: list[LanguageModel.Tool] | None = None,
        output_schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
        top_p: float = 1.0,
        max_tokens: int | None = None,
    ) -> tuple[
        LanguageModel.Context,
        LanguageModel.ResponseToken | None,
    ]:
        if tools is not None and output_schema is not None:
            raise ValueError(
                "Cannot use tools and an output schema in the same invocation"
            )

        input_context = [
            self._serialize_context_item(item) for item in context
        ]

        text_config = (
            self._serialize_text_config(output_schema)
            if output_schema is not None
            else None
        )

        max_output_tokens = max_tokens if max_tokens is not None else None
        input_temperature = (
            temperature if self._supports_temperature_and_top_p else None
        )
        input_top_p = top_p if self._supports_temperature_and_top_p else None
        input_tools: list[dict[str, Any]] = (
            [self._serialize_tool(tool) for tool in tools]
            if tools is not None
            else []
        )
        if (
            output_schema is None
            and self._enable_web_search
            and self._supports_web_search
        ):
            input_tools.append(self._web_search_tool)

        request = dict(
            input=input_context,
            max_output_tokens=max_output_tokens
            if max_output_tokens is not None
            else omit,
            model=self._model_type_id,
            temperature=input_temperature
            if input_temperature is not None
            else omit,
            text=text_config or omit,
            tools=input_tools or omit,
            top_p=input_top_p if input_top_p is not None else omit,
        )

        match self._model_type:
            case LanguageModelType.GPT_5_4 | LanguageModelType.GPT_5_4_MINI:
                response, response_token = await self.__invoke_openai(
                    request,
                    last_response_token,
                )
            case LanguageModelType.GEMMA_4_26B_A4B:
                response, response_token = await self.__invoke_openrouter(
                    request
                )
            case _:
                raise ValueError(f"Unsupported model: {self._model_type}")

        response_items = []
        for item in response.output:
            # The SDK can parse OpenRouter's search event as a message.
            if getattr(item, "type", None) == "openrouter:web_search":
                continue

            match item:
                case ResponseOutputMessage():
                    response_items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem.TEXT_MESSAGE(
                                item
                            ),
                        )
                        if output_schema is None
                        else OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem.STRUCTURE_MESSAGE(
                                item
                            ),
                        )
                    )
                case ResponseFunctionToolCall():
                    response_items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem.TOOL_CALL(
                                item
                            ),
                        )
                    )
                case ResponseReasoningItem():
                    response_items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem.REASONING(item),
                        )
                    )
                case ResponseFunctionWebSearch():
                    response_items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem.WEB_SEARCH_CALL(
                                item
                            ),
                        )
                    )
                case _:
                    # TODO: log that we skipped an item
                    pass

        return response_items, response_token

    async def __invoke_openai(
        self,
        request: dict[str, Any],
        last_response_token: LanguageModel.ResponseToken | None,
    ) -> tuple[Response, OpenAIResponseToken]:
        if (
            last_response_token is not None
            and not isinstance(last_response_token, OpenAIResponseToken)
        ):
            raise ValueError("Incompatible response token.")

        response = await self._client.responses.create(
            previous_response_id=(
                last_response_token.id
                if last_response_token is not None
                else omit
            ),
            **request,
        )
        return response, OpenAIResponseToken(response.id)

    async def __invoke_openrouter(
        self,
        request: dict[str, Any],
    ) -> tuple[Response, None]:
        response = await self._client.responses.create(**request)
        return response, None

    def _serialize_text_config(
        self, output_schema: dict[str, Any]
    ) -> dict[str, Any]:
        return OpenAITextConfig(
            format=OpenAIOutputSchema(
                name="output_format", schema=output_schema
            )
        ).model_dump(by_alias=True)

    def _serialize_context_item(
        self, item: LanguageModel.ContextItem
    ) -> dict[str, Any]:
        match item.content:
            case LanguageModel.ContextItem.Content(
                kind=LanguageModel.ContextItem.Content.IMAGE_URL
            ) if not self.supports_images:
                raise ValueError(f"{self._model_type} does not support \
images: {item.content}")
            case _:
                pass

        if not isinstance(item, OpenAIContextItem):
            raise ValueError
        return item._dictionary_representation()

    def _serialize_tool(self, tool: LanguageModel.Tool) -> dict[str, Any]:
        required_args = []
        arg_dict = {}
        for arg in tool.arguments:
            arg_dict[arg.name] = TypeAdapter(arg.data_type).json_schema()
            arg_dict[arg.name]["description"] = arg.description
            if arg.is_required:
                required_args.append(arg.name)

        return OpenAIResponsesTool(
            name=tool.name,
            description=tool.description,
            parameters=OpenAIResponsesTool.Parameters(
                properties=arg_dict, required=required_args
            ),
        ).model_dump()

    @staticmethod
    def _base_url_for_model(model_type: LanguageModelType) -> str | None:
        match model_type:
            case LanguageModelType.GPT_5_4 | LanguageModelType.GPT_5_4_MINI:
                return None
            case LanguageModelType.GEMMA_4_26B_A4B:
                return "https://openrouter.ai/api/v1"
            case _:
                raise ValueError("Invalid model for OpenAI")

    @property
    def _model_type_id(self) -> str:
        match self._model_type:
            case LanguageModelType.GPT_5_4:
                return "gpt-5.4"
            case LanguageModelType.GPT_5_4_MINI:
                return "gpt-5.4-mini"
            case LanguageModelType.GEMMA_4_26B_A4B:
                return "google/gemma-4-26b-a4b-it"
            case _:
                raise ValueError(f"{self._model_type} not valid 🙅🏻‍♂️")

    @property
    def _supports_temperature_and_top_p(self) -> bool:
        return self._model_type in (
            LanguageModelType.GPT_5_4,
            LanguageModelType.GEMMA_4_26B_A4B,
        )

    @property
    def supports_images(self) -> bool:
        return self._model_type in (
            LanguageModelType.GPT_5_4,
            LanguageModelType.GEMMA_4_26B_A4B,
        )

    @property
    def _supports_web_search(self) -> bool:
        return self._model_type in (
            LanguageModelType.GPT_5_4,
            LanguageModelType.GPT_5_4_MINI,
            LanguageModelType.GEMMA_4_26B_A4B,
        )

    @property
    def _web_search_tool(self) -> dict[str, Any]:
        match self._model_type:
            case LanguageModelType.GPT_5_4 | LanguageModelType.GPT_5_4_MINI:
                return {"type": "web_search"}
            case LanguageModelType.GEMMA_4_26B_A4B:
                return {
                    "type": "openrouter:web_search",
                    "parameters": {"engine": "exa", "max_results": 5},
                }
            case _:
                raise ValueError(f"{self._model_type} not a valid model type")


class OpenAIContextItem(LanguageModel.ContextItem):
    class BackingItem(TaggedEnum):
        TEXT_MESSAGE = ResponseOutputMessage
        STRUCTURE_MESSAGE = ResponseOutputMessage
        TOOL_CALL = ResponseFunctionToolCall
        REASONING = ResponseReasoningItem
        WEB_SEARCH_CALL = ResponseFunctionWebSearch
        CUSTOM = LanguageModel.ContextItem.Content

    def __init__(
        self, role: LanguageModel.ContextItem.Role, backing_item: BackingItem
    ):
        self.__role = role
        self.__backing_item = backing_item

    @property
    def role(self) -> LanguageModel.ContextItem.Role:
        return self.__role

    @property
    def content(self) -> LanguageModel.ContextItem.Content:
        match self.__backing_item:
            case self.BackingItem(kind=self.BackingItem.CUSTOM, payload=content):
                return content
            case self.BackingItem(
                kind=self.BackingItem.TEXT_MESSAGE, payload=message
            ):
                if isinstance(message.content, str):
                    content = message.content
                else:
                    content = message.content[0].text
                return LanguageModel.ContextItem.Content.TEXT(content)
            case self.BackingItem(
                kind=self.BackingItem.STRUCTURE_MESSAGE, payload=message
            ):
                if isinstance(message.content, str):
                    content = message.content
                else:
                    content = message.content[0].text
                parsed_output = json.loads(content)
                return LanguageModel.ContextItem.Content.STRUCTURE(
                    parsed_output
                )
            case self.BackingItem(
                kind=self.BackingItem.TOOL_CALL, payload=tool_call
            ):
                return LanguageModel.ContextItem.Content.TOOL_CALL(
                    (
                        tool_call.call_id,
                        tool_call.name,
                        json.loads(tool_call.arguments),
                    )
                )
            case self.BackingItem(kind=self.BackingItem.REASONING):
                return LanguageModel.ContextItem.Content.METADATA()
            case self.BackingItem(kind=self.BackingItem.WEB_SEARCH_CALL):
                return LanguageModel.ContextItem.Content.METADATA()
            case _:
                raise ValueError

    @property
    def citations(self) -> tuple[LanguageModel.Citation, ...]:
        match self.__backing_item:
            case self.BackingItem(
                kind=self.BackingItem.TEXT_MESSAGE, payload=message
            ) | self.BackingItem(
                kind=self.BackingItem.STRUCTURE_MESSAGE, payload=message
            ):
                citations = []
                for part in message.content:
                    for annotation in getattr(part, "annotations", ()) or ():
                        url = getattr(annotation, "url", None)
                        if not url:
                            continue
                        citations.append(
                            LanguageModel.Citation(
                                url=url,
                                title=getattr(annotation, "title", None),
                                excerpt=getattr(annotation, "content", None),
                            )
                        )
                return tuple(citations)
            case _:
                return ()

    def _dictionary_representation(self) -> dict[str, Any]:
        match self.__backing_item:
            case self.BackingItem(
                kind=self.BackingItem.CUSTOM, 
                payload=content
            ):
                openai_role = self.__role_to_openai_role(self.__role)
                match content:
                    case LanguageModel.ContextItem.Content(
                        kind=LanguageModel.ContextItem.Content.TEXT,
                        payload=message,
                    ):
                        model = OpenAIContextItem.__make_text_message(
                            message, openai_role
                        )
                    case LanguageModel.ContextItem.Content(
                        kind=LanguageModel.ContextItem.Content.IMAGE_URL,
                        payload=url,
                    ):
                        model = OpenAIContextItem.__make_image_message(
                            url, openai_role
                        )
                    case LanguageModel.ContextItem.Content(
                        kind=LanguageModel.ContextItem.Content.STRUCTURE,
                        payload=structure,
                    ):
                        model = OpenAIContextItem.__make_text_message(
                            json.dumps(structure), openai_role
                        )
                    case LanguageModel.ContextItem.Content(
                        kind=LanguageModel.ContextItem.Content.TOOL_CALL,
                        payload=(id, name, args),
                    ):
                        # TODO: log warning; we shouldn't get here
                        model = ResponseFunctionToolCall(
                            type="function_call",
                            call_id=id,
                            name=name,
                            arguments=json.dumps(args),
                        )
                    case LanguageModel.ContextItem.Content(
                        kind=LanguageModel.ContextItem.Content.TOOL_RESULT,
                        payload=(id, result),
                    ):
                        if result.image_urls:
                            model = OpenAIResponsesToolResult(
                                call_id=id,
                                output=[
                                    OpenAIResponsesContentPart.Text(
                                        text=result.text
                                    ),
                                    *(
                                        OpenAIResponsesContentPart.Image(url)
                                        for url in result.image_urls
                                    ),
                                ],
                            )
                        else:
                            model = OpenAIResponsesToolResult(
                                call_id=id, output=json.dumps(result.text)
                            )
                    case LanguageModel.ContextItem.Content(
                        kind=LanguageModel.ContextItem.Content.METADATA
                    ):
                        raise ValueError
                    case _:
                        raise ValueError
            case self.BackingItem(
                kind=self.BackingItem.TEXT_MESSAGE, payload=message
            ) | self.BackingItem(
                kind=self.BackingItem.STRUCTURE_MESSAGE, payload=message
            ):
                model = cast(ResponseOutputMessage, message)
            case self.BackingItem(
                kind=self.BackingItem.TOOL_CALL, payload=tool_call
            ):
                model = cast(ResponseFunctionToolCall, tool_call)
            case self.BackingItem(
                kind=self.BackingItem.WEB_SEARCH_CALL, payload=web_search_call
            ):
                model = cast(ResponseFunctionWebSearch, web_search_call)
            case self.BackingItem(
                kind=self.BackingItem.REASONING, payload=reasoning
            ):
                model = cast(ResponseReasoningItem, reasoning)
                # ⚠ HACK ⚠
                # Multi-turn tool calling fails unless the "status" entry
                # is removed from the reasoning item dictionary.
                dumped = model.model_dump()
                del dumped["status"]
                return dumped
            case _:
                raise ValueError

        return model.model_dump(exclude_none=True)

    @staticmethod
    def __make_text_message(
        text: str, role: OpenAIRole
    ) -> OpenAIResponsesInputMessage:
        return OpenAIResponsesInputMessage(
            role=role,
            content=[OpenAIResponsesContentPart.Text(text=text)],
        )

    @staticmethod
    def __make_image_message(
        url: str, role: OpenAIRole
    ) -> OpenAIResponsesInputMessage:
        return OpenAIResponsesInputMessage(
            role=role,
            content=[OpenAIResponsesContentPart.Image(image_url=url)],
        )

    @staticmethod
    def __role_to_openai_role(
        role: LanguageModel.ContextItem.Role,
    ) -> OpenAIRole:
        match role:
            case LanguageModel.ContextItem.Role.ASSISTANT:
                return OpenAIRole.ASSISTANT
            case LanguageModel.ContextItem.Role.SYSTEM:
                return OpenAIRole.SYSTEM
            case LanguageModel.ContextItem.Role.USER:
                return OpenAIRole.USER
            case LanguageModel.ContextItem.Role.TOOL:
                return OpenAIRole.TOOL
            case _:
                raise ValueError(f"Invalid role: {role}")
