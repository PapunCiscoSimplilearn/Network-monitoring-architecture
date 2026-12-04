from fastapi import APIRouter

from app.dependencies import DeviceServiceDependency
from app.models import AlertResponse

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertResponse])
def list_alerts(
    service: DeviceServiceDependency,
) -> list[AlertResponse]:
    return service.list_alerts()