from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status

from ragkart_domain.enums import Role
from ragkart_domain.settings import settings


@dataclass
class Actor:
    role: Role
    subject: str


def _parse_bearer(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")
    parts = authorization.strip().split(" ", maxsplit=1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid bearer token format")
    return parts[1]


def get_actor(authorization: str | None = Header(default=None)) -> Actor:
    token = _parse_bearer(authorization)
    mapping = {
        settings.viewer_token: Actor(role=Role.viewer, subject="viewer"),
        settings.operator_token: Actor(role=Role.operator, subject="operator"),
        settings.admin_token: Actor(role=Role.admin, subject="admin"),
    }
    actor = mapping.get(token)
    if not actor:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return actor


def require_role(min_role: Role):
    order = {
        Role.viewer: 1,
        Role.operator: 2,
        Role.admin: 3,
    }

    def dep(actor: Actor = Depends(get_actor)) -> Actor:
        if order[actor.role] < order[min_role]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return actor

    return dep