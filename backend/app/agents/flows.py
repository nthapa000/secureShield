"""The three agents as plain functions: intake, eligibility, renewal. All tools go via the gate."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.agents import explain, gate, rules
from app.agents.gate import ToolResult
from app.agents.models import AgentRun
from app.agents.sources import ClaimSource, ClaimView
from app.platform.public import queue_email


# Intake: check documents; ask for the missing ones. Returns True when documents are complete.
def intake(session: Session, run: AgentRun, source: ClaimSource, claim: ClaimView) -> bool:
    """Check the claim's documents and send a request when some are due."""
    args = {"claimNo": claim.claim_no}
    checked = gate.call_tool(
        session,
        run,
        "CLAIMS_INTAKE",
        "check_documents",
        args,
        lambda: check_documents(source, claim),
    )
    missing = checked.output["missing"]
    if not missing:
        return True
    gate.call_tool(
        session,
        run,
        "CLAIMS_INTAKE",
        "send_document_request",
        args,
        lambda: send_document_request(session, claim, missing),
    )
    return False


# Tool: list the claim's documents and which are due now.
def check_documents(source: ClaimSource, claim: ClaimView) -> ToolResult:
    """Return the missing document types."""
    documents = source.documents_of(claim.claim_no)
    missing = rules.missing_documents([(d.doc_type, d.status) for d in documents])
    return ToolResult(output={"missing": missing, "total": len(documents)})


# Tool: ask the customer for the missing documents (an inbox email, no approval needed).
def send_document_request(session: Session, claim: ClaimView, missing: list[str]) -> ToolResult:
    """Queue the request email when the customer is known."""
    if claim.customer_id:
        body = f"Please upload: {', '.join(missing)} for claim {claim.claim_no}."
        queue_email(session, user_id=claim.customer_id, subject="Documents needed", body=body)
    return ToolResult(output={"documents": missing})


# Eligibility: read the policy, find the clause, then propose (never decide) with code-made numbers.
def eligibility(
    session: Session, run: AgentRun, source: ClaimSource, claim: ClaimView, user_id: UUID
) -> None:
    """Create a decision proposal for a person to approve."""
    args = {"claimNo": claim.claim_no}
    policy = source.policy(claim.policy_no)
    gate.call_tool(
        session,
        run,
        "ELIGIBILITY",
        "read_policy",
        {"policyNo": claim.policy_no},
        lambda: ToolResult(output={"found": policy is not None}),
    )
    found = claim.eligibility
    if policy is None or found is None:
        return
    reasons = " ".join(found.reasons)
    topic = "waiting periods" if "WAITING" in reasons else "non-payable items"
    refs = source.search(topic, policy.plan_name, policy.wording_version)
    gate.call_tool(
        session,
        run,
        "ELIGIBILITY",
        "search_knowledge_base",
        {"query": f"{policy.plan_name} {topic}"},
        lambda: ToolResult(output={"found": len(refs)}, sources=refs),
    )
    gate.call_tool(
        session,
        run,
        "ELIGIBILITY",
        "create_decision_proposal",
        args,
        lambda: propose(session, user_id, claim, policy.wording_version, refs),
        context_text=claim.text,
    )


# Tool: build the proposal from the claims rules' answer; the model only rewords the reason.
def propose(
    session: Session, user_id: UUID, claim: ClaimView, wording: str, refs: list[str]
) -> ToolResult:
    """Return a proposed ToolResult with proposal, amount, authority and confidence."""
    found = claim.eligibility
    label = rules.proposal_label(found.proposal)
    amount = found.payable if label != "REJECT" else 0
    draft = (
        f"{label}: "
        + ("; ".join(found.reasons) or "all rules satisfied")
        + f" (wording {wording})."
    )
    return ToolResult(
        output={"proposal": label, "amount": amount, "billed": found.billed},
        reason=explain.phrase_reason(session, user_id, draft),
        sources=refs,
        confidence=rules.confidence(label, found.reasons),
        required_role=rules.required_authority(label, found.payable, found.billed),
        status="proposed",
    )


# Renewal: remind inside the 30-day window; never touches a premium.
def renewal(session: Session, run: AgentRun, source: ClaimSource, policy_no: str) -> None:
    """Send a renewal reminder when one is due."""
    policy = source.policy(policy_no)
    if policy is None or not rules.should_remind(policy.days_to_renewal, policy.renewed):
        return
    gate.call_tool(
        session,
        run,
        "RENEWAL",
        "send_renewal_reminder",
        {"policyNo": policy_no},
        lambda: send_reminder(session, policy),
    )


# Tool: queue the reminder email (channel and wording only; the premium is not read or changed).
def send_reminder(session: Session, policy) -> ToolResult:
    """Queue the reminder when the customer is known."""
    if policy.customer_id:
        body = f"Your policy {policy.policy_no} renews in {policy.days_to_renewal} days."
        queue_email(session, user_id=policy.customer_id, subject="Renewal reminder", body=body)
    return ToolResult(output={"daysToRenewal": policy.days_to_renewal})
