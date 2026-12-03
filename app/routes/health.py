from fastapi import APIRouter

from app.db.database import SessionDependency
from app.models import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    db_session: SessionDependency,
) -> HealthResponse:
    return HealthResponse(status="ok")