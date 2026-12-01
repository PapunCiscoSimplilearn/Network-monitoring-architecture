from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, status

from app.models import DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import DeviceService

router = APIRouter(prefix="/devices", tags=["devices"])
device_service = DeviceService()


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate) -> DeviceResponse:
    return device_service.create_device(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices() -> list[DeviceResponse]:
    return device_service.list_devices()


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(device_id: UUID) -> DeviceResponse:
    device = device_service.get_device(device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return device


@router.patch("/{device_id}", response_model=DeviceResponse)
def update_device(device_id: UUID, payload: StatusUpdate) -> DeviceResponse:
    device = device_service.update_device(device_id, payload)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return device


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(device_id: UUID) -> Response:
    if not device_service.delete_device(device_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)