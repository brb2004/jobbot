from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps_api import get_current_user
from app.core.db_core import get_session
from app.schemas.issues_schemas import IssueOut
from app.services import issues_services

router = APIRouter(prefix="/issues", tags=["issues"])


@router.get("", response_model=list[IssueOut])
async def issues(resume: UUID | None = None, s=Depends(get_session), user_id=Depends(get_current_user)):
    return await issues_services.for_user(s, user_id, resume)
