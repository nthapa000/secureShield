"""What the agents read: a small interface and the production source over public.py files."""

from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.claims import public as claims
from app.knowledge import public as knowledge
from app.policy import public as policy
from app.shared import clock

PLAN_NAMES = {
    "OI-CB": "Care Basic",
    "OI-CP": "Care Plus",
    "BG-FS": "Family Shield",
    "HL-PH": "Premier Health",
}


@dataclass
class Eligibility:
    """The claims rules' answer: engine proposal, payable and billed amounts, reasons."""

    proposal: str
    payable: int
    billed: int
    reasons: list[str] = field(default_factory=list)


@dataclass
class ClaimView:
    """A claim as the agents see it; text is untrusted claim and bill text (data only)."""

    claim_no: str
    policy_no: str
    plan_id: str
    eligibility: Eligibility | None
    text: str = ""
    customer_id: UUID | None = None


@dataclass
class DocumentView:
    """One claim document and its status (RECEIVED, DUE, DUE_AFTER_DISCHARGE)."""

    doc_type: str
    status: str


@dataclass
class PolicyView:
    """The policy facts the agents need."""

    policy_no: str
    plan_id: str
    plan_name: str
    wording_version: str
    days_to_renewal: int
    renewed: bool = False
    customer_id: UUID | None = None


class ClaimSource(Protocol):
    """Read access for the agents, plus the one write: applying a person's decision."""

    def claim(self, claim_no: str) -> ClaimView | None: ...

    def documents_of(self, claim_no: str) -> list[DocumentView]: ...

    def policy(self, policy_no: str) -> PolicyView | None: ...

    def search(self, query: str, plan_name: str, wording_version: str) -> list[str]: ...

    def apply_decision(
        self, claim_no: str, decision: str, amount: int, reason: str, decided_by: UUID, role: str
    ) -> None: ...


# Production source over claims, policy and knowledge public.py (stubs until B and C merge).
class PublicSource:
    """ClaimSource over the other modules' public interfaces."""

    def __init__(self, session: Session):
        self.session = session

    def claim(self, claim_no: str) -> ClaimView | None:
        file = claims.get_claim_file(self.session, claim_no)
        if file is None:
            return None
        found = file.eligibility
        eligibility = None
        if found is not None:
            fallback = "APPROVE_PARTIAL" if found.eligible else "REJECT"
            proposal = found.proposal or fallback
            eligibility = Eligibility(proposal, found.payable, file.estimate, found.reasons)
        return ClaimView(
            file.claim_no, file.policy_no, file.plan_id, eligibility, "", file.customer_id
        )

    def documents_of(self, claim_no: str) -> list[DocumentView]:
        file = claims.get_claim_file(self.session, claim_no)
        return [DocumentView(d.doc_type, d.status) for d in file.documents] if file else []

    def policy(self, policy_no: str) -> PolicyView | None:
        context = policy.get_policy_context(self.session, policy_no)
        if context is None:
            return None
        days = (context.end_date - clock.today()).days
        name = PLAN_NAMES.get(context.plan_id, context.plan_id)
        return PolicyView(
            policy_no,
            context.plan_id,
            name,
            context.wording_version,
            days,
            False,
            context.customer_id,
        )

    def search(self, query: str, plan_name: str, wording_version: str) -> list[str]:
        passages = knowledge.search(
            self.session,
            f"{plan_name} {query}",
            audience="STAFF",
            plan_id=None,
            as_of=clock.today(),
        )
        return [f"{p.document} / {p.section} / {p.version}" for p in passages]

    def apply_decision(
        self, claim_no: str, decision: str, amount: int, reason: str, decided_by: UUID, role: str
    ) -> None:
        # Agents propose PAY; claims records APPROVE (full estimate) or PARTIAL.
        if decision == "REFER_MEDICAL_REVIEW":
            return  # stays in the staff queue for a medical review
        if decision == "PAY":
            file = claims.get_claim_file(self.session, claim_no)
            full = file is not None and amount >= file.estimate
            decision = "APPROVE" if full else "PARTIAL"
        claims.apply_decision(self.session, claim_no, decision, amount, reason, decided_by, role)
