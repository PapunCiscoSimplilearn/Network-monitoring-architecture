from uuid import UUID

from app.events import (
    DeviceCreated,
    DeviceDeleted,
    DeviceUpdated,
    EventPublisher,
    event_publisher,
)
from app.models import DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository


class DeviceService:
    def __init__(
        self,
        repository: InMemoryDeviceRepository | None = None,
        events: EventPublisher | None = None,
    ) -> None:
        self._repository = repository or InMemoryDeviceRepository()
        self._events = events or event_publisher

    def create_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = self._repository.add_device(payload)
        self._events.publish(DeviceCreated(device))
        return device

    def list_devices(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        return self._repository.get_device(device_id)

    def update_device(self, device_id: UUID, payload: StatusUpdate) -> DeviceResponse | None:
        device = self._repository.update_status(device_id, payload)
        if device is not None:
            self._events.publish(DeviceUpdated(device))
        return device

    def delete_device(self, device_id: UUID) -> bool:
        deleted = self._repository.delete(device_id)
        if deleted:
            self._events.publish(DeviceDeleted(device_id))
        return deleted