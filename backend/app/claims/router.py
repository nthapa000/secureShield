"""Claims routes (Phase 0 stubs in MAIN_PLAN 9.2 shapes; owner: Track C)."""

from typing import Any

from fastapi import APIRouter, Body, Depends, File, Form, UploadFile

from app.shared.auth import CurrentUser, require_roles

router = APIRouter()
STAFF_ROLES = ("CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER")

STUB_CLAIM = {
    "claimNo": "CL-26-0388",
    "status": "INTIMATED",
    "tracker": [
        {"step": "INTIMATED", "status": "DONE", "date": "2026-11-24"},
        {"step": "DOCUMENTS_COMPLETE", "status": "PENDING", "date": None},
        {"step": "ELIGIBILITY_CHECK", "status": "PENDING", "date": None},
        {"step": "DECISION", "status": "PENDING", "date": None},
    ],
    "documents": [
        {"type": "ID_OR_HEALTH_CARD", "status": "DUE"},
        {"type": "DOCTOR_ADVICE", "status": "DUE"},
        {"type": "COST_ESTIMATE", "status": "DUE"},
        {"type": "DISCHARGE_SUMMARY", "status": "DUE_AFTER_DISCHARGE"},
    ],
}


# Stub for POST /api/claims.
@router.post("/claims", status_code=201)
def raise_claim(
    body: dict[str, Any] = Body(...), _user: CurrentUser = Depends(require_roles("CUSTOMER"))
) -> dict:
    """Return the brief's first claim."""
    return STUB_CLAIM


# Stub for GET /api/claims.
@router.get("/claims")
def my_claims(_user: CurrentUser = Depends(require_roles("CUSTOMER"))) -> dict:
    """Return the caller's claims."""
    return {"items": [STUB_CLAIM], "page": 1, "size": 20, "total": 1}


# Stub for GET /api/claims/{claimNo}.
@router.get("/claims/{claim_no}")
def claim_detail(
    claim_no: str, _user: CurrentUser = Depends(require_roles("CUSTOMER", *STAFF_ROLES))
) -> dict:
    """Return one claim with tracker and documents."""
    return {**STUB_CLAIM, "claimNo": claim_no}


# Stub for POST /api/claims/{claimNo}/documents (multipart).
@router.post("/claims/{claim_no}/documents")
def upload_document(
    claim_no: str,
    type: str = Form(...),
    file: UploadFile = File(...),
    _user: CurrentUser = Depends(require_roles("CUSTOMER")),
) -> dict:
    """Pretend the document was stored."""
    return {**STUB_CLAIM, "claimNo": claim_no}


# Stub for GET /api/staff/claims.
@router.get("/staff/claims")
def staff_queue(_user: CurrentUser = Depends(require_roles(*STAFF_ROLES))) -> dict:
    """Return the claims queue."""
    item = {
        "claimNo": "CL-26-0388",
        "customerName": "Neha Kulkarni",
        "planName": "Care Plus",
        "estimate": 125000,
        "eligibility": {
            "eligible": True,
            "payable": 112500,
            "reasons": ["Consumables not payable"],
        },
        "requiredAuthority": "SENIOR_CLAIMS_MANAGER",
        "status": "ELIGIBILITY_CHECK",
        "waitingSince": "2026-11-24",
    }
    return {"items": [item], "page": 1, "size": 20, "total": 1}


# Stub for POST /api/claims/{claimNo}/decision.
@router.post("/claims/{claim_no}/decision")
def decide(
    claim_no: str,
    body: dict[str, Any] = Body(...),
    _user: CurrentUser = Depends(require_roles(*STAFF_ROLES)),
) -> dict:
    """Pretend the decision was saved."""
    return {"claimNo": claim_no, "status": "DECIDED", "decision": body.get("decision")}
