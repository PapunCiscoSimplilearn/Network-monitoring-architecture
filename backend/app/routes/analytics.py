from fastapi import APIRouter

from app.dependencies import DeviceServiceDependency
from app.models import DeviceAnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
    service: DeviceServiceDependency,
) -> DeviceAnalyticsResponse:
    return service.get_device_analytics()