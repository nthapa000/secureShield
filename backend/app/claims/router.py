"""Claims routes (MAIN_PLAN 9.1, 9.2). Thin: auth and validation, then services."""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.claims import service
from app.claims.schemas import DecisionRequest, RaiseClaimRequest
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session

router = APIRouter()
STAFF_ROLES = ("CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER")
MAX_PAGE_SIZE = 50


# POST /api/claims: a customer raises a claim on their own policy.
@router.post("/claims", status_code=201)
def raise_claim(
    body: RaiseClaimRequest,
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Register the claim and return it with the documents due."""
    return service.raise_claim(session, user, body)


# GET /api/claims: the caller's claims.
@router.get("/claims")
def my_claims(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=MAX_PAGE_SIZE),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return a page of the caller's claims."""
    return service.list_own(session, user, page, size)


# GET /api/claims/{claimNo}: the owner or claims staff (404 otherwise).
@router.get("/claims/{claim_no}")
def claim_detail(
    claim_no: str,
    user: CurrentUser = Depends(require_roles("CUSTOMER", *STAFF_ROLES)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return one claim with tracker and documents."""
    return service.get_claim(session, user, claim_no)


# POST /api/claims/{claimNo}/documents (multipart): only the file name is kept.
@router.post("/claims/{claim_no}/documents")
def upload_document(
    claim_no: str,
    type: str = Form(...),
    file: UploadFile = File(...),
    user: CurrentUser = Depends(require_roles("CUSTOMER")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Mark the document received and return the claim."""
    return service.upload_document(
        session, user, claim_no, type, file.filename or "", file.size or 0
    )


# GET /api/staff/claims: the claims queue for staff.
@router.get("/staff/claims")
def staff_queue(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=MAX_PAGE_SIZE),
    _user: CurrentUser = Depends(require_roles(*STAFF_ROLES)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return the open claims."""
    return service.staff_queue(session, page, size)


# POST /api/claims/{claimNo}/decision: a person decides, within their authority.
@router.post("/claims/{claim_no}/decision")
def decide(
    claim_no: str,
    body: DecisionRequest,
    user: CurrentUser = Depends(require_roles(*STAFF_ROLES)),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Record the decision and return the claim."""
    return service.decide(session, user, claim_no, body)
