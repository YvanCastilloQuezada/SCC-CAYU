"""The host scorer of evals.agent:build_eval, and the check its cases run.

`build_scorer` is named by [tool.cayu.improvement.host_scorers] in pyproject.toml.
Cayu Cloud's evaluator calls it in a process of its own and decides each case
from the output the agent's run recorded, so a change to the agent never grades
itself. evals/agent.py runs the same `ExpectedOutput` check, so it is defined once.

The text each case's output must contain is in evals/private/expected-output.json,
which the evaluator withholds from the tree the agent runs in. Where it is
withheld, `ExpectedOutput` reports itself unavailable and the host scorer decides
the case. Each check reads only the final output: that is all the host scorer
gets of a run.
"""

import hashlib
import json
import re
from pathlib import Path

from cayu.evals import (
    EvalAssertion,
    EvalAssertionResult,
    EvalContext,
    FinalOutputMatches,
)

EXPECTED_OUTPUT = Path(__file__).resolve().parent / "private" / "expected-output.json"


def expected_outputs() -> dict[str, str] | None:
    """Each case's expected text by case id, or None where the file is withheld."""

    try:
        return json.loads(EXPECTED_OUTPUT.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


class ExpectedOutput(EvalAssertion):
    """The run's final output contains the text expected for `case_id`."""

    def __init__(self, case_id: str) -> None:
        self.case_id = case_id

    @property
    def reads_final_output_only(self) -> bool:
        return True

    @property
    def assertion_revision(self) -> str:
        # What the check compares with, so a changed reference changes the revision.
        expected = (expected_outputs() or {}).get(self.case_id)
        held = json.dumps([self.name, self.case_id, expected])
        return "sha256:" + hashlib.sha256(held.encode("utf-8")).hexdigest()

    async def evaluate(self, context: EvalContext) -> EvalAssertionResult:
        expected = expected_outputs()
        if expected is None:
            return self.unavailable(
                "The expected output is withheld from this process; the host scorer "
                "decides this case."
            )
        if self.case_id not in expected:
            return self.error(f"expected-output.json has no {self.case_id!r}.")
        check = FinalOutputMatches(re.escape(expected[self.case_id]))
        result = await check.evaluate(context)
        # Reported as this check, with its revision, though FinalOutputMatches decides.
        return result.model_copy(
            update={"name": self.name, "assertion_revision": self.assertion_revision}
        )


def build_scorer() -> dict[str, list[EvalAssertion]]:
    """Each case's checks by case id, for the evaluator's host scorer."""

    return {case_id: [ExpectedOutput(case_id)] for case_id in expected_outputs() or {}}
