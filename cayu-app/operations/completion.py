"""Completion verification and result resolution boundaries.

A task bound to a work contract completes only when the contract's verifier
accepts what the agent proposed; the agent saying it is done is not enough.
cited_reply_contract() is the example: the agent answers a request, and a
deterministic verifier checks that the reply quotes the request's reference. A
rejected reply goes back to the agent with the verifier's gaps. Copy it for your
own verified work and replace the check. See
`uv run --no-sync cayu guide verified-work`.
"""

import hashlib

from cayu import CayuApp, Message, RunRequest
from cayu.messages import MessageRole
from cayu.runtime import ExecutionProfileBehaviorIdentity
from cayu.sessions import MAX_CHILD_SESSION_RESULT_MAX_CHARS, SessionStore
from cayu.tasks import (
    CompletionContinuationPolicy,
    CompletionProposalCreate,
    CompletionCriterionOutcome,
    CompletionGap,
    CompletionRejectionAction,
    CompletionResultReference,
    CompletionResultResolverRef,
    CompletionSatisfactionBasis,
    CompletionVerdict,
    CompletionVerifierDecision,
    CompletionVerifierRef,
    CriterionOutcomeStatus,
    WorkContractDraft,
    WorkCriterion,
    WorkEvidenceReference,
    WorkEvidenceRequirement,
    completion_result_sha256,
)
from cayu.verification import (
    CompletionResultResolver,
    CompletionResultResolverRequest,
    CompletionResultUnavailable,
    CompletionVerifierRequest,
    DeterministicCompletionVerifier,
    VerifiedTaskHandler,
    VerifiedTaskHandlerReport,
    VerifiedTaskPreparationContext,
    VerifiedTaskProposalContext,
)

from agents.agent import AGENT

CITED_REPLY = "cited-reply"


def cited_reply_contract() -> WorkContractDraft:
    """The definition of done every cited-reply task is bound to."""

    # Bump the version when the check changes, so a task already running is never
    # judged by a different check than the one it started with.
    version = "1"
    fingerprint = hashlib.sha256(f"{CITED_REPLY}:{version}".encode()).hexdigest()
    return WorkContractDraft(
        contract_id=CITED_REPLY,
        version=int(version),
        objective="Answer the request and quote its reference exactly.",
        criteria=(
            WorkCriterion(
                criterion_id="cites-reference",
                ordinal=1,
                description="The final reply contains the request's reference.",
                evidence_requirement_ids=("reply",),
            ),
        ),
        evidence_requirements=(
            WorkEvidenceRequirement(
                requirement_id="reply",
                kind="session.reply",
                description="The agent's final reply, bound by its digest.",
            ),
        ),
        verifier=CompletionVerifierRef(
            verifier_id=CITED_REPLY,
            version=version,
            configuration_fingerprint=fingerprint,
        ),
        result_resolver=CompletionResultResolverRef(
            resolver_id=CITED_REPLY,
            version=version,
            configuration_fingerprint=fingerprint,
        ),
        # A rejection starts another attempt on the same session; the attempt and
        # repeated-gap ceilings are the library's defaults.
        continuation_policy=CompletionContinuationPolicy(
            rejection_action=CompletionRejectionAction.CONTINUE
        ),
    )


async def load_reply(sessions: SessionStore, session_id: str) -> str | None:
    """The agent's latest reply in a session, or None when it can't be read whole."""

    # The largest bounded read of a session's latest reply that the stores serve.
    loaded = await sessions.load_latest_transcript_text(
        session_id,
        role=MessageRole.ASSISTANT,
        max_chars=MAX_CHILD_SESSION_RESULT_MAX_CHARS,
    )
    if loaded is None or loaded[1]:
        return None
    return loaded[0]


def reply_evidence(reply: str | None) -> WorkEvidenceReference:
    if reply is None:
        return WorkEvidenceReference(
            kind="session.reply",
            reference_id="reply",
            requirement_id="reply",
            available=False,
            unavailable_reason="reply.unavailable",
        )
    return WorkEvidenceReference(
        kind="session.reply",
        reference_id="reply",
        requirement_id="reply",
        digest=hashlib.sha256(reply.encode()).hexdigest(),
    )


def reply_result(reply: str | None) -> CompletionResultReference:
    """The result a proposal claims; the resolver rebuilds it after acceptance."""

    return CompletionResultReference(
        kind="session.reply",
        reference_id="reply",
        digest=completion_result_sha256({"reply": reply}),
    )


class CitedReplyVerifier(DeterministicCompletionVerifier):
    """Read-only: judges the proposed reply against the reference in the task record."""

    def __init__(self, app: CayuApp) -> None:
        self._app = app

    @property
    def execution_profile_identity(self) -> ExecutionProfileBehaviorIdentity:
        return ExecutionProfileBehaviorIdentity(
            name="cayu-app.cited_reply_verifier",
            behavior_version="1",
            implementation_version="1",
        )

    async def verify(
        self, request: CompletionVerifierRequest
    ) -> CompletionVerifierDecision:
        # The expected value comes from the task record, never from the agent.
        task = await self._app.task_store.load_task(request.attempt.task_id)
        reference = None if task is None else task.input.get("reference")
        reply = await load_reply(self._app.session_store, request.attempt.session_id)
        evidence = reply_evidence(reply)
        # Only the exact reply the agent proposed can be judged.
        proposed = (
            reply is not None
            and request.proposal.evidence_references == (evidence,)
            and request.proposal.result == reply_result(reply)
        )
        task_input_missing = not isinstance(reference, str)
        if task_input_missing:
            # No attempt by the agent can supply a missing task input.
            verdict, status, code, summary = (
                CompletionVerdict.BLOCKED,
                CriterionOutcomeStatus.UNVERIFIABLE,
                "input.unavailable",
                "The task has no reference to check the reply against.",
            )
        elif not proposed:
            verdict, status, code, summary = (
                CompletionVerdict.REJECTED,
                CriterionOutcomeStatus.UNVERIFIABLE,
                "reply.unavailable",
                "The proposed reply is not the session's latest reply.",
            )
        elif reference not in reply:
            verdict, status, code, summary = (
                CompletionVerdict.REJECTED,
                CriterionOutcomeStatus.UNSATISFIED,
                "reply.missing_reference",
                f"The reply must quote the reference {reference} exactly.",
            )
        else:
            verdict, status, code, summary = (
                CompletionVerdict.ACCEPTED,
                CriterionOutcomeStatus.SATISFIED,
                "reply.cites_reference",
                "",
            )
        accepted = verdict is CompletionVerdict.ACCEPTED
        cited = (evidence,) if proposed else ()
        return CompletionVerifierDecision(
            verdict=verdict,
            criterion_outcomes=(
                CompletionCriterionOutcome(
                    criterion_id="cites-reference",
                    status=status,
                    reason_code=code,
                    satisfaction_basis=CompletionSatisfactionBasis.EVIDENCE
                    if accepted
                    else None,
                    evidence_references=cited,
                ),
            ),
            gaps=()
            if accepted
            else (
                CompletionGap(
                    criterion_id="cites-reference",
                    code=code,
                    # A missing task input is the application's gap, not the reply's.
                    evidence_requirement_ids=() if task_input_missing else ("reply",),
                    summary=summary,
                ),
            ),
            evidence_references=cited,
        )


class CitedReplyResolver(CompletionResultResolver):
    """Rebuild the accepted result; Cayu checks it matches the proposal's digest."""

    def __init__(self, app: CayuApp) -> None:
        self._app = app

    async def resolve(
        self, request: CompletionResultResolverRequest
    ) -> dict[str, object]:
        reply = await load_reply(self._app.session_store, request.attempt.session_id)
        if reply is None:
            raise CompletionResultUnavailable(
                "The accepted reply can no longer be read."
            )
        return {"reply": reply}


class CitedReplyHandler(VerifiedTaskHandler):
    """Start the agent and turn its reply into a claim; the verifier decides.

    Both callbacks are read-only: recovery may call either of them again.
    """

    def __init__(self, app: CayuApp) -> None:
        self._app = app

    async def prepare(self, context: VerifiedTaskPreparationContext) -> RunRequest:
        request = context.task.input.get("request")
        reference = context.task.input.get("reference")
        if not isinstance(request, str) or not isinstance(reference, str):
            raise ValueError("The task needs a request and a reference.")
        return RunRequest(
            agent_name=AGENT.name,
            messages=[
                Message.text(
                    "user",
                    f"{context.contract.objective}\n"
                    f"Request: {request}\nReference: {reference}",
                )
            ],
        )

    async def propose(
        self, context: VerifiedTaskProposalContext
    ) -> VerifiedTaskHandlerReport:
        reply = await load_reply(self._app.session_store, context.attempt.session_id)
        return VerifiedTaskHandlerReport(
            proposal=CompletionProposalCreate(
                proposal_id=context.proposal_id,
                attempt_id=context.attempt.attempt_id,
                result=reply_result(reply),
                evidence_references=(reply_evidence(reply),),
            )
        )


def register_verified_work(app: CayuApp) -> None:
    """Register the contract's handler, verifier and resolver, before any worker runs.

    Any task worker (`run_task_worker`) then runs cited-reply tasks.
    """

    contract = cited_reply_contract()
    app.register_verified_task_handler(contract.contract_id, CitedReplyHandler(app))
    app.register_completion_verifier(contract.verifier, CitedReplyVerifier(app))
    app.register_completion_result_resolver(
        contract.result_resolver, CitedReplyResolver(app)
    )
