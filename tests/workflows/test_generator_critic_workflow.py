from unittest.mock import AsyncMock, MagicMock

import pytest

from prawn.workflows import (
    Critique,
    GeneratorCriticWorkflow,
    WorkflowExhaustedError,
)


def make_session(*, outputs):
    session = MagicMock()
    session.input = AsyncMock()
    session.output = AsyncMock(side_effect=outputs)
    return session


def make_workflow(*, generator_outputs, critic_outputs, max_attempts=3):
    generator = make_session(outputs=generator_outputs)
    critic_sessions = [
        make_session(outputs=[critique]) for critique in critic_outputs
    ]
    generator_factory = MagicMock(return_value=generator)
    critic_factory = MagicMock(side_effect=critic_sessions)
    workflow = GeneratorCriticWorkflow(
        generator=generator_factory,
        critic=critic_factory,
        generation_prompt="Generate an answer.",
        critic_prompt="Evaluate the answer.",
        output_type=str,
        max_attempts=max_attempts,
    )
    return workflow, generator, generator_factory, critic_sessions, critic_factory


@pytest.mark.asyncio
async def test_returns_candidate_when_critic_approves():
    workflow, generator, generator_factory, critics, critic_factory = (
        make_workflow(
            generator_outputs=["answer"],
            critic_outputs=[Critique(approved=True)],
        )
    )

    result = await workflow.respond("question")

    assert result == "answer"
    generator_factory.assert_called_once_with()
    generator.input.assert_awaited_once_with(
        "Generate an answer.",
        "Input:\nquestion",
    )
    critic_factory.assert_called_once_with()
    critics[0].input.assert_awaited_once_with(
        "Evaluate the answer.",
        "Input:\nquestion",
        "Candidate:\nanswer",
    )


@pytest.mark.asyncio
async def test_regenerates_with_feedback_until_approved():
    workflow, generator, _, critics, _ = make_workflow(
        generator_outputs=["bad", "good"],
        critic_outputs=[
            Critique(approved=False, feedback="Be more precise."),
            Critique(approved=True),
        ],
    )

    result = await workflow.respond("question")

    assert result == "good"
    assert generator.input.await_args_list[1].args == (
        "The previous candidate was rejected. Generate a corrected candidate "
        "using this feedback:\nBe more precise.",
    )
    assert critics[1].input.await_args.args[-1] == "Candidate:\ngood"


@pytest.mark.asyncio
async def test_raises_when_attempts_are_exhausted():
    workflow, _, _, _, _ = make_workflow(
        generator_outputs=["bad", "still bad"],
        critic_outputs=[
            Critique(approved=False, feedback="Try again."),
            Critique(approved=False, feedback="Still not good."),
        ],
        max_attempts=2,
    )

    with pytest.raises(WorkflowExhaustedError) as error:
        await workflow.respond("question")

    assert error.value.attempts == 2
    assert error.value.candidate == "still bad"
    assert error.value.critique.feedback == "Still not good."
