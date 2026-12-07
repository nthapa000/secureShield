"""JWT login helpers and role checks (HS256, role inside the token)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings
from app.shared import clock
from app.shared.errors import AppError

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    """The signed-in caller, taken from the token only."""

    id: UUID
    role: str
    email: str


# Sign a token holding the user id, role, email and expiry.
def create_access_token(user_id: UUID, role: str, email: str) -> str:
    """Return a signed JWT for the user."""
    settings = get_settings()
    expires = clock.now() + timedelta(minutes=settings.jwt_ttl_minutes)
    claims = {"sub": str(user_id), "role": role, "email": email, "exp": expires}
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")


# FastAPI dependency: the caller, or 401 when the token is missing or expired.
def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """Decode the bearer token into a CurrentUser."""
    unauthenticated = AppError("UNAUTHENTICATED", "Please sign in to continue.", 401)
    if credentials is None:
        raise unauthenticated
    try:
        claims = jwt.decode(
            credentials.credentials, get_settings().jwt_secret, algorithms=["HS256"]
        )
    except jwt.PyJWTError:
        raise unauthenticated from None
    return CurrentUser(id=UUID(claims["sub"]), role=claims["role"], email=claims["email"])


# Build a dependency that allows only the listed roles (403 otherwise).
def require_roles(*roles: str) -> Callable[..., CurrentUser]:
    """Return a dependency that checks the caller's role."""

    def check(user: CurrentUser = Depends(current_user)) -> CurrentUser:
        if user.role not in roles:
            raise AppError("FORBIDDEN", "You do not have access to this action.", 403)
        return user

    return check
