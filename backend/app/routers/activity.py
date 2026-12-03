from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.common import Page, PageParams, paginate


router = APIRouter(prefix="/admin/activity", tags=["Admin Activity Log"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]


class ActivityEntry(BaseModel):
    id: int
    admin_id: int | None
    admin_name: str
    action: str
    entity_type: str
    entity_id: int | None
    details: str
    created_at: datetime


@router.get("/", response_model=Page[ActivityEntry])
def list_activity(
    db: DB,
    admin: Admin,
    params: Annotated[PageParams, Depends()],
    entity_type: Annotated[str | None, Query(max_length=30)] = None,
    entity_id: Annotated[int | None, Query()] = None,
    admin_id: Annotated[int | None, Query()] = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
):
    """Admin: who changed what, newest first."""
    statement = select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc())

    if entity_type:
        statement = statement.where(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        statement = statement.where(AuditLog.entity_id == entity_id)
    if admin_id is not None:
        statement = statement.where(AuditLog.admin_id == admin_id)

    search = (search or "").strip()
    if search:
        pattern = f"%{search}%"
        statement = statement.where(
            or_(AuditLog.details.ilike(pattern), AuditLog.action.ilike(pattern))
        )

    page = paginate(db, statement, params)
    page["items"] = [
        ActivityEntry(
            id=entry.id,
            admin_id=entry.admin_id,
            admin_name=entry.admin.full_name if entry.admin else "Deleted admin",
            action=entry.action,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            details=entry.details,
            created_at=entry.created_at,
        )
        for entry in page["items"]
    ]
    return page
