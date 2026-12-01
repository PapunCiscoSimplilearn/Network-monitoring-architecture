from __future__ import annotations

from uuid import UUID

from app.events import (
    DeviceCreated,
    DeviceDeleted,
    DeviceUpdated,
    EventPublisher,
    create_offline_alert,
    event_publisher,
)
from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(
        self,
        repository: DeviceRepository,
        events: EventPublisher | None = None,
    ) -> None:
        self._repository = repository
        self._events = events if events is not None else event_publisher

    def register(self, payload: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(payload.device_id) is not None:
            raise DeviceAlreadyExistsError(f"Device {payload.device_id} already exists")
        device = self._repository.add_device(payload)
        self._events.publish(DeviceCreated(device))
        return device

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def get(self, device_id: UUID) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        return device

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse:
        previous = self.get(device_id)
        device = self._repository.update_status(device_id, payload)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        if previous.status == "online" and device.status == "offline":
            create_offline_alert(self._repository, device_id)
        self._events.publish(DeviceUpdated(device))
        return device

    def delete_device(self, device_id: UUID) -> bool:
        deleted = self._repository.delete(device_id)
        if not deleted:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        self._events.publish(DeviceDeleted(device_id))
        return True