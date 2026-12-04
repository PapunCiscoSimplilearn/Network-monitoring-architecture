from uuid import UUID
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
import structlog

from app.dependencies import DeviceServiceDependency
from app.auth import require_admin
from app.models import DeviceCreate, DeviceResponse, DeviceSummaryResponse, StatusUpdate
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
logger = structlog.get_logger("netpulse")


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "A device with this ID already exists."
        }
    },
)
def create_device(
    payload: DeviceCreate,
    service: DeviceServiceDependency,
) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=str(payload.device_id))
    return service.register(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(
    service: DeviceServiceDependency,
    status_filter: Literal["online", "offline"] | None = Query(
        default=None, alias="status"
    ),
    device_type: Literal["router", "switch", "server"] | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
) -> list[DeviceResponse]:
    return service.list(
        status=status_filter,
        device_type=device_type,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/summary", response_model=DeviceSummaryResponse)
def get_device_summary(
    service: DeviceServiceDependency,
) -> DeviceSummaryResponse:
    return service.get_device_summary()


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found."}},
)
def get_device(
    device_id: UUID,
    service: DeviceServiceDependency,
) -> DeviceResponse:
    return service.get(device_id)


@router.get("/{device_id}/probe")
async def probe_device(
    device_id: UUID,
    service: DeviceServiceDependency,
) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(str(device_id))


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    dependencies=[Depends(require_admin)],
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found."}},
)
def update_device(
    device_id: UUID,
    payload: StatusUpdate,
    service: DeviceServiceDependency,
) -> DeviceResponse:
    return service.update_status(device_id, payload)

