from typing import Any, cast

import pytest

from prawn.primitives import LanguageModel
from prawn.sessions.LanguageModelSession import LanguageModelSession
from tests.conftest import StubLanguageModel, MockContextItem


class MockTool:
    def __init__(
        self,
        name: str,
        result: str = "tool result",
        image_urls: tuple[str, ...] = (),
    ):
        self._name = name
        self._result = LanguageModel.Tool.Result(result, image_urls)
        self.calls: list[dict[str, Any]] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return "mock"

    @property
    def arguments(self) -> list[LanguageModel.Tool.Argument]:
        return []

    async def execute(self, args: dict[str, Any]) -> LanguageModel.Tool.Result:
        self.calls.append(args)
        return self._result


def text_item(text: str) -> MockContextItem:
    return MockContextItem(
        role=LanguageModel.ContextItem.Role.ASSISTANT,
        content=LanguageModel.ContextItem.Content.TEXT(text),
    )


def tool_call_item(
    call_id: str, name: str, args: dict[str, Any]
) -> MockContextItem:
    return MockContextItem(
        role=LanguageModel.ContextItem.Role.ASSISTANT,
        content=LanguageModel.ContextItem.Content.TOOL_CALL(
            (call_id, name, args)
        ),
    )


class SequenceModel(StubLanguageModel):
    """Returns responses from a predefined sequence on each invoke call."""

    def __init__(self, *responses: list[MockContextItem]):
        # cast: list[MockContextItem] satisfies ContextItem structurally;
        # cast bridges list invariance at the storage boundary.
        self._responses: list[LanguageModel.Context] = [
            cast(LanguageModel.Context, r) for r in responses
        ]
        self._index = 0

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
        response = self._responses[self._index]
        self._index += 1
        return response, None


async def test_respond_no_tools_returns_text():
    session = LanguageModelSession(cast(LanguageModel, StubLanguageModel()))
    await session.input("hello")
    assert await session.respond() == "mock response"


async def test_respond_tool_call_executes_and_returns_text():
    tool = MockTool("get_weather", result="sunny")
    model = SequenceModel(
        [tool_call_item("call-1", "get_weather", {"city": "NYC"})],
        [text_item("It is sunny in NYC.")],
    )
    session = LanguageModelSession(cast(LanguageModel, model))
    await session.input("What's the weather?")

    result = await session.respond(tools=[tool])

    assert result == "It is sunny in NYC."
    assert tool.calls == [{"city": "NYC"}]


async def test_respond_multiple_tool_calls_in_one_turn():
    tool_a = MockTool("tool_a", result="result_a")
    tool_b = MockTool("tool_b", result="result_b")
    model = SequenceModel(
        [tool_call_item("call-1", "tool_a", {}), tool_call_item("call-2", "tool_b", {})],
        [text_item("done")],
    )
    session = LanguageModelSession(cast(LanguageModel, model))
    await session.input("go")

    result = await session.respond(tools=[tool_a, tool_b])

    assert result == "done"
    assert len(tool_a.calls) == 1
    assert len(tool_b.calls) == 1


async def test_respond_tool_results_passed_to_next_invoke():
    tool = MockTool("lookup", result="42")
    captured: list[LanguageModel.Context] = []

    class RecordingModel(StubLanguageModel):
        def __init__(self):
            self._call = 0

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
            captured.append(context)
            self._call += 1
            if self._call == 1:
                return cast(LanguageModel.Context, [tool_call_item("call-1", "lookup", {})]), None
            return cast(LanguageModel.Context, [text_item("the answer is 42")]), None

    session = LanguageModelSession(cast(LanguageModel, RecordingModel()))
    await session.input("what is the answer?")
    await session.respond(tools=[tool])

    assert len(captured) == 2
    tool_result_items = [
        item for item in captured[1]
        if item.role == LanguageModel.ContextItem.Role.TOOL
    ]
    assert len(tool_result_items) == 1


async def test_respond_injects_tool_image_urls_into_next_context():
    tool = MockTool(
        "lookup", 
        result="42", 
        image_urls=("http://img/1.png", "http://img/2.png")
    )
    captured: list[LanguageModel.Context] = []

    class RecordingModel(StubLanguageModel):
        def __init__(self):
            self._call = 0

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
            captured.append(context)
            self._call += 1
            if self._call == 1:
                return cast(LanguageModel.Context, [tool_call_item("call-1", "lookup", {})]), None
            return cast(LanguageModel.Context, [text_item("done")]), None

    session = LanguageModelSession(cast(LanguageModel, RecordingModel()))
    await session.input("look this up")
    await session.respond(tools=[tool])

    assert len(captured) == 2
    image_items = [
        item for item in captured[1]
        if item.content.kind is LanguageModel.ContextItem.Content.IMAGE_URL
    ]
    assert [item.content.payload for item in image_items] == [
        "http://img/1.png", "http://img/2.png"
    ]
    assert all(
        item.role == LanguageModel.ContextItem.Role.USER
        for item in image_items
    )


async def test_respond_skips_tool_image_urls_when_model_does_not_support_images():
    tool = MockTool("lookup", result="42", image_urls=("http://img/1.png",))
    captured: list[LanguageModel.Context] = []

    class NoImageModel(StubLanguageModel):
        def __init__(self):
            self._call = 0

        @property
        def supports_images(self) -> bool:
            return False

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
            captured.append(context)
            self._call += 1
            if self._call == 1:
                return cast(LanguageModel.Context, [tool_call_item("call-1", "lookup", {})]), None
            return cast(LanguageModel.Context, [text_item("done")]), None

    session = LanguageModelSession(cast(LanguageModel, NoImageModel()))
    await session.input("look this up")
    await session.respond(tools=[tool])

    assert len(captured) == 2
    image_items = [
        item for item in captured[1]
        if item.content.kind is LanguageModel.ContextItem.Content.IMAGE_URL
    ]
    assert image_items == []


async def test_respond_max_iterations_raises():
    tool = MockTool("loop_tool")
    model = SequenceModel(*[[tool_call_item("call-1", "loop_tool", {})] for _ in range(5)])
    session = LanguageModelSession(cast(LanguageModel, model))
    await session.input("go")

    with pytest.raises(RuntimeError, match="did not terminate"):
        await session.respond(tools=[tool], max_iterations=3)


async def test_respond_no_text_no_tool_calls_raises():
    model = SequenceModel([
        MockContextItem(
            role=LanguageModel.ContextItem.Role.ASSISTANT,
            content=LanguageModel.ContextItem.Content.METADATA(None),
        )
    ])
    session = LanguageModelSession(cast(LanguageModel, model))
    await session.input("go")

    with pytest.raises(ValueError, match="neither text nor tool calls"):
        await session.respond()
