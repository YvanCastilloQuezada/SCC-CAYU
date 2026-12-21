from cayu.evals import (
    EvalCase,
    EvalPlan,
    EvalSuite,
    ScriptedModelProvider,
    SessionCompleted,
)
from cayu.sessions import InMemorySessionStore
from cayu.storage import InMemoryKnowledgeStore
from cayu.tasks import InMemoryTaskStore
from cayu import Message, RunRequest
from cayu.providers import ModelStreamEvent
from cayu.runtime import ExecutionProfileBehaviorIdentity

from app import build_app
from evals.agent_scorer import ExpectedOutput

# Each case's request by case id. evals/private/held-out.toml seals some of them
# for improvement missions on Cayu Cloud; the rest are development cases.
REQUESTS = {
    "returns-output": "Handle this request",
    "returns-output-reworded": "Please take care of this request",
}


def scripted_reply(request):
    return [
        ModelStreamEvent.text_delta("Agent result."),
        ModelStreamEvent.completed({"finish_reason": "stop"}),
    ]


# The same reply to every request, so the cases may run in any order or at once.
class ScriptedReply(ScriptedModelProvider):
    def __init__(self) -> None:
        super().__init__(response_factory=scripted_reply)

    @property
    def execution_profile_identity(self) -> ExecutionProfileBehaviorIdentity:
        # A reply function is opaque; this names it the same way in every process,
        # so `cayu eval run --processes` admits each worker.
        return ExecutionProfileBehaviorIdentity(
            name="cayu-app.evals.scripted-reply",
            behavior_version="1",
            implementation_version="1",
        )


def build_eval() -> EvalPlan:
    provider = ScriptedReply()
    app = build_app(
        provider=provider,
        session_store=InMemorySessionStore(),
        task_store=InMemoryTaskStore(),
        knowledge_store=InMemoryKnowledgeStore(),
    )
    suite = EvalSuite(
        id="agent-output",
        cases=[
            EvalCase(
                id=case_id,
                request=RunRequest(
                    agent_name="cayu-app",
                    messages=[Message.text("user", text)],
                ),
                # evals/agent_scorer.py defines ExpectedOutput, which Cayu Cloud's
                # evaluator also runs on its own to decide each case.
                assertions=[SessionCompleted(), ExpectedOutput(case_id)],
            )
            for case_id, text in REQUESTS.items()
        ],
    )
    return EvalPlan(app=app, suite=suite)
