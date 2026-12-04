from __future__ import annotations

from uuid import UUID

import structlog

from app.events import (
    DeviceCreated,
    DeviceDeleted,
    DeviceUpdated,
    EventPublisher,
    create_offline_alert,
    event_publisher,
)
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummaryResponse,
    StatusUpdate,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger("netpulse")


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: UUID) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: UUID) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} was not found")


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
            raise DeviceAlreadyExistsError(payload.device_id)
        device = self._repository.add_device(payload)
        self._events.publish(DeviceCreated(device))
        logger.info("device_registered", device_id=str(device.device_id))
        return device

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def get_device_summary(self) -> DeviceSummaryResponse:
        devices = self._repository.list_devices()
        status_counts = {"online": 0, "offline": 0}
        device_types = set()

        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummaryResponse(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def get(self, device_id: UUID) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get_device(self, device_id: UUID) -> DeviceResponse:
        return self.get(device_id)

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse:
        previous = self.get(device_id)
        device = self._repository.update_status(device_id, payload)
        if device is None:
            raise DeviceNotFoundError(device_id)
        logger.info(
            "device_status_changed",
            device_id=str(device_id),
            previous_status=previous.status,
            status=device.status,
        )
        if previous.status == "online" and device.status == "offline":
            create_offline_alert(self._repository, device_id)
            logger.info("offline_alert_created", device_id=str(device_id))
        self._events.publish(DeviceUpdated(device))
        return device

    def delete_device(self, device_id: UUID) -> bool:
        deleted = self._repository.delete(device_id)
        if not deleted:
            raise DeviceNotFoundError(f"Device {device_id} was not found")
        self._events.publish(DeviceDeleted(device_id))
        return True