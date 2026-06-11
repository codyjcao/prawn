#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Any, Literal, Annotated, cast
from dataclasses import dataclass
from enum import Enum, auto
import json

from pydantic import (
    PlainSerializer,
    TypeAdapter,
    BaseModel,
    Field,
)
from openai import AsyncOpenAI
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseReasoningItem,
    ResponseOutputMessage,
    Response,
)
from openai.types.chat import ChatCompletionMessageFunctionToolCall

from prawn.util import TaggedEnum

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


class OpenAIAPI(Enum):
    RESPONSES = auto()
    CHAT_COMPLETIONS = auto()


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


class OpenAIResponsesInputMessage(BaseModel):
    @dataclass
    class Text:
        text: str
        type: Literal["input_text"] = "input_text"

    @dataclass
    class Image:
        image_url: str
        type: Literal["input_image"] = "input_image"

    type: Literal["message"] = "message"
    role: Annotated[
        OpenAIRole, PlainSerializer(lambda v: v.value, return_type=str)
    ]
    content: list[Text | Image]


class OpenAIChatCompletionsInputMessage(BaseModel):
    @dataclass
    class Text:
        text: str
        type: Literal["text"] = "text"

    @dataclass
    class Image:
        @dataclass
        class URL:
            url: str

        image_url: URL
        type: Literal["image_url"] = "image_url"

    role: Annotated[
        OpenAIRole, PlainSerializer(lambda v: v.value, return_type=str)
    ]
    content: list[Text | Image]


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
    output: str


class OpenAIChatCompletionsTool(BaseModel):
    class Function(BaseModel):
        class Parameters(BaseModel):
            type: Literal["object"] = "object"
            properties: dict[str, dict[str, Any]]
            required: list[str] | None = None

        name: str
        description: str
        parameters: Parameters

    type: Literal["function"] = "function"
    function: Function


class OpenAIChatCompletionsToolCall(BaseModel):
    role: Literal["assistant"] = "assistant"
    content: str | None = None
    tool_calls: list[ChatCompletionMessageFunctionToolCall]


class OpenAIChatCompletionsToolResult(BaseModel):
    role: Literal["tool"] = "tool"
    tool_call_id: str
    content: str


@dataclass(frozen=True)
class OpenAIResponseToken(LanguageModel.ResponseToken):
    api: OpenAIAPI
    id: str | None = None


class OpenAILanguageModel(LanguageModel):
    def __init__(self, model_type: LanguageModelType, api_key: str):
        self._model_type = model_type
        self._client = AsyncOpenAI(api_key=api_key)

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
    ) -> tuple[LanguageModel.Context, LanguageModel.ResponseToken]:
        if tools is not None and output_schema is not None:
            raise ValueError(
                "Cannot use tools and an output schema in the same invocation"
            )
        
        return await self._invoke_responses(
            context,
            last_response_token,
            tools,
            output_schema,
            temperature,
            top_p,
            max_tokens,
        )

    async def _invoke_responses(
        self,
        context: LanguageModel.Context,
        last_response_token: LanguageModel.ResponseToken | None = None,
        tools: list[LanguageModel.Tool] | None = None,
        output_schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
        top_p: float = 1.0,
        max_tokens: int | None = None,
    ) -> tuple[LanguageModel.Context, LanguageModel.ResponseToken | None]:
        input_context = [
            self._serialize_context_item(item, OpenAIAPI.RESPONSES)
            for item in context
        ]

        # Last response token *must* be an OpenAIResponseToken 
        # for the Responses API
        if (
            last_response_token is not None and (
                not isinstance(last_response_token, OpenAIResponseToken)
                or last_response_token.api is not OpenAIAPI.RESPONSES
            )
        ):
            raise ValueError("Incompatible response token.")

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
        input_tools = (
            [self._serialize_tool(tool, OpenAIAPI.RESPONSES) for tool in tools]
            if tools is not None
            else None
        )
        
        model_type = self._model_type_id
        previous_response_id = (last_response_token.id 
                                if last_response_token is not None
                                else None)

        response: Response = await self._client.responses.create(
            input=input_context,
            previous_response_id=previous_response_id,
            max_output_tokens=max_output_tokens,
            model=model_type,
            temperature=input_temperature,
            text=text_config,
            tools=input_tools,
            top_p=input_top_p,
        )

        response_items = []
        for item in response.output:
            match item:
                case ResponseOutputMessage():
                    response_items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem\
                                .RESPONSES_TEXT_MESSAGE(
                                item
                            ),
                        )
                        if output_schema is None
                        else OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem\
                                .RESPONSES_STRUCTURE_MESSAGE(
                                item
                            ),
                        )
                    )
                case ResponseFunctionToolCall():
                    response_items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem.RESPONSES_TOOL_CALL(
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
                case _:
                    # TODO: log that we skipped an item
                    pass

        return response_items, OpenAIResponseToken(OpenAIAPI.RESPONSES, 
                                                   response.id)

    async def _invoke_chat_completions(
        self,
        context: LanguageModel.Context,
        tools: list[LanguageModel.Tool] | None = None,
        temperature: float = 0.1,
        top_p: float = 1.0,
        max_tokens: int | None = None,
    ) -> tuple[LanguageModel.Context, LanguageModel.ResponseToken | None]:
        model_type = self._model_type_id
        input_context = [
            self._serialize_context_item(item, OpenAIAPI.CHAT_COMPLETIONS)
            for item in context
        ]

        max_output_tokens = max_tokens if max_tokens is not None else None
        input_temperature = (
            temperature if self._supports_temperature_and_top_p else None
        )
        input_top_p = top_p if self._supports_temperature_and_top_p else None
        input_tools = (
            [
                self._serialize_tool(tool, OpenAIAPI.CHAT_COMPLETIONS)
                for tool in tools
            ]
            if tools is not None
            else None
        )

        completion = await self._client.chat.completions.create(
            messages=input_context,
            model=model_type,
            max_tokens=max_output_tokens,
            temperature=input_temperature,
            tools=input_tools,
            top_p=input_top_p,
        )

        response = completion.choices[0].message
        content = response.content

        items: LanguageModel.Context = [
            OpenAIContextItem(
                LanguageModel.ContextItem.Role.ASSISTANT,
                OpenAIContextItem.BackingItem.CHAT_COMPLETIONS_MESSAGE(
                    content
                ),
            )
        ]

        raw_tool_calls = response.tool_calls or []
        for tool_call in raw_tool_calls:
            match tool_call:
                case ChatCompletionMessageFunctionToolCall():
                    items.append(
                        OpenAIContextItem(
                            LanguageModel.ContextItem.Role.ASSISTANT,
                            OpenAIContextItem.BackingItem\
                                .CHAT_COMPLETIONS_TOOL_CALL(
                                tool_call
                            ),
                        )
                    )
                case _:
                    raise NotImplementedError

        return items, OpenAIResponseToken(OpenAIAPI.CHAT_COMPLETIONS)

    def _serialize_text_config(
        self, output_schema: dict[str, Any]
    ) -> dict[str, Any]:
        return OpenAITextConfig(
            format=OpenAIOutputSchema(
                name="output_format", schema=output_schema
            )
        ).model_dump(by_alias=True)

    def _serialize_context_item(
        self, item: LanguageModel.ContextItem, api: OpenAIAPI
    ) -> dict[str, Any]:
        match item.content:
            case LanguageModel.ContextItem.Content(
                case=LanguageModel.ContextItem.Content.IMAGE_URL
            ) if not self._supports_images:
                raise ValueError(f"{self._model_type} does not support \
images: {item.content}")
            case _:
                pass

        if not isinstance(item, OpenAIContextItem):
            raise ValueError
        return item._dictionary_representation(api)

    def _serialize_tool(
        self, tool: LanguageModel.Tool, api: OpenAIAPI
    ) -> dict[str, Any]:
        required_args = []
        arg_dict = {}
        for arg in tool.arguments:
            arg_dict[arg.name] = TypeAdapter(arg.data_type).json_schema()
            arg_dict[arg.name]["description"] = arg.description
            if arg.is_required:
                required_args.append(arg.name)

        match api:
            case OpenAIAPI.RESPONSES:
                return OpenAIResponsesTool(
                    name=tool.name,
                    description=tool.description,
                    parameters=OpenAIResponsesTool.Parameters(
                        properties=arg_dict, required=required_args
                    ),
                ).model_dump()
            case OpenAIAPI.CHAT_COMPLETIONS:
                return OpenAIChatCompletionsTool(
                    function=OpenAIChatCompletionsTool.Function(
                        name=tool.name,
                        description=tool.description,
                        parameters=OpenAIChatCompletionsTool.Function\
                            .Parameters(
                            properties=arg_dict, required=required_args
                        ),
                    )
                ).model_dump()
            case _:
                raise ValueError

    @property
    def _model_type_id(self) -> str:
        match self._model_type:
            case LanguageModelType.GPT_5_4:
                return "gpt-5.4"
            case LanguageModelType.GPT_5_4_MINI:
                return "gpt-5.4-mini"
            case _:
                raise ValueError(f"Model not supported: {self._model_type}")

    @property
    def _supports_temperature_and_top_p(self) -> bool:
        return self._model_type in (
            LanguageModelType.GPT_5_4,
        )

    @property
    def _supports_images(self) -> bool:
        return self._model_type not in (
            LanguageModelType.GPT_5_4_MINI,
        )


class OpenAIContextItem(LanguageModel.ContextItem):
    class BackingItem(TaggedEnum):
        RESPONSES_TEXT_MESSAGE = ResponseOutputMessage
        RESPONSES_STRUCTURE_MESSAGE = ResponseOutputMessage
        RESPONSES_TOOL_CALL = ResponseFunctionToolCall
        CHAT_COMPLETIONS_MESSAGE = str
        CHAT_COMPLETIONS_TOOL_CALL = ChatCompletionMessageFunctionToolCall
        REASONING = ResponseReasoningItem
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
            case self.BackingItem(case=self.BackingItem.CUSTOM, item=content):
                return content
            case self.BackingItem(
                case=self.BackingItem.RESPONSES_TEXT_MESSAGE, item=message
            ):
                if isinstance(message.content, str):
                    content = message.content
                else:
                    content = message.content[0].text
                return LanguageModel.ContextItem.Content.TEXT(content)
            case self.BackingItem(
                case=self.BackingItem.RESPONSES_STRUCTURE_MESSAGE, item=message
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
                case=self.BackingItem.RESPONSES_TOOL_CALL, item=tool_call
            ):
                return LanguageModel.ContextItem.Content.TOOL_CALL(
                    (
                        tool_call.call_id,
                        tool_call.name,
                        json.loads(tool_call.arguments),
                    )
                )
            case self.BackingItem(
                case=self.BackingItem.CHAT_COMPLETIONS_MESSAGE, item=message
            ):
                return LanguageModel.ContextItem.Content.TEXT(message)
            case self.BackingItem(
                case=self.BackingItem.CHAT_COMPLETIONS_TOOL_CALL,
                item=tool_call,
            ):
                tool_call = cast(
                    ChatCompletionMessageFunctionToolCall, tool_call
                )
                return LanguageModel.ContextItem.Content.TOOL_CALL(
                    (
                        tool_call.id,
                        tool_call.function.name,
                        json.loads(tool_call.function.arguments),
                    )
                )
            case self.BackingItem(case=self.BackingItem.REASONING):
                return LanguageModel.ContextItem.Content.METADATA()
            case _:
                raise ValueError

    def _dictionary_representation(self, api: OpenAIAPI) -> dict[str, Any]:
        match self.__backing_item:
            case self.BackingItem(case=self.BackingItem.CUSTOM, item=content):
                openai_role = self.__role_to_openai_role(self.__role)
                match content:
                    case LanguageModel.ContextItem.Content(
                        case=LanguageModel.ContextItem.Content.TEXT,
                        item=message,
                    ):
                        model = OpenAIContextItem.__make_text_message_by_api(
                            api, message, openai_role
                        )
                    case LanguageModel.ContextItem.Content(
                        case=LanguageModel.ContextItem.Content.IMAGE_URL,
                        item=url,
                    ):
                        model = OpenAIContextItem.__make_image_message_by_api(
                            api, url, openai_role
                        )
                    case LanguageModel.ContextItem.Content(
                        case=LanguageModel.ContextItem.Content.STRUCTURE,
                        item=structure,
                    ):
                        model = OpenAIContextItem.__make_text_message_by_api(
                            api, json.dumps(structure), openai_role
                        )
                    case LanguageModel.ContextItem.Content(
                        case=LanguageModel.ContextItem.Content.TOOL_CALL,
                        item=(id, name, args),
                    ):
                        # TODO: log warning; we shouldn't get here
                        model = ResponseFunctionToolCall(
                            type="function_call",
                            call_id=id,
                            name=name,
                            arguments=json.dumps(args),
                        )
                    case LanguageModel.ContextItem.Content(
                        case=LanguageModel.ContextItem.Content.TOOL_RESULT,
                        item=(id, payload),
                    ):
                        match api:
                            case OpenAIAPI.RESPONSES:
                                model = OpenAIResponsesToolResult(
                                    call_id=id, output=json.dumps(payload)
                                )
                            case OpenAIAPI.CHAT_COMPLETIONS:
                                model = OpenAIChatCompletionsToolResult(
                                    tool_call_id=id,
                                    content=json.dumps(payload),
                                )
                    case LanguageModel.ContextItem.Content(
                        case=LanguageModel.ContextItem.Content.METADATA
                    ):
                        raise ValueError
                    case _:
                        raise ValueError
            case self.BackingItem(
                case=self.BackingItem.RESPONSES_TEXT_MESSAGE, item=message
            ) | self.BackingItem(
                case=self.BackingItem.RESPONSES_STRUCTURE_MESSAGE, item=message
            ):
                model = cast(ResponseOutputMessage, message)
            case self.BackingItem(
                case=self.BackingItem.RESPONSES_TOOL_CALL, item=tool_call
            ):
                model = cast(ResponseFunctionToolCall, tool_call)
            case self.BackingItem(
                case=self.BackingItem.CHAT_COMPLETIONS_MESSAGE, item=message
            ):
                openai_role = self.__role_to_openai_role(self.__role)
                model = OpenAIContextItem.__make_text_message_by_api(
                    api, message, openai_role
                )
            case self.BackingItem(
                case=self.BackingItem.CHAT_COMPLETIONS_TOOL_CALL,
                item=tool_call,
            ):
                model = OpenAIChatCompletionsToolCall(tool_calls=[tool_call])
            case self.BackingItem(
                case=self.BackingItem.REASONING, item=reasoning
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

        return model.model_dump()

    @staticmethod
    def __make_text_message_by_api(
        api: OpenAIAPI, text: str, role: OpenAIRole
    ) -> OpenAIResponsesInputMessage | OpenAIChatCompletionsInputMessage:
        match api:
            case OpenAIAPI.CHAT_COMPLETIONS:
                return OpenAIChatCompletionsInputMessage(
                    role=role,
                    content=[
                        OpenAIChatCompletionsInputMessage.Text(text=text)
                    ],
                )
            case OpenAIAPI.RESPONSES:
                return OpenAIResponsesInputMessage(
                    role=role,
                    content=[OpenAIResponsesInputMessage.Text(text=text)],
                )
            case _:
                raise ValueError(f"Invalid api: {api}")

    @staticmethod
    def __make_image_message_by_api(
        api: OpenAIAPI, url: str, role: OpenAIRole
    ) -> OpenAIResponsesInputMessage | OpenAIChatCompletionsInputMessage:
        match api:
            case OpenAIAPI.CHAT_COMPLETIONS:
                wrapped_url = OpenAIChatCompletionsInputMessage.Image.URL(
                    url=url
                )
                return OpenAIChatCompletionsInputMessage(
                    role=role,
                    content=[
                        OpenAIChatCompletionsInputMessage.Image(
                            image_url=wrapped_url
                        )
                    ],
                )
            case OpenAIAPI.RESPONSES:
                return OpenAIResponsesInputMessage(
                    role=role,
                    content=[OpenAIResponsesInputMessage.Image(image_url=url)],
                )
            case _:
                raise ValueError(f"Invalid api: {api}")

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
                raise ValueError
