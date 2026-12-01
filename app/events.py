from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TypeAlias
from uuid import UUID

from app.models import AlertResponse, DeviceResponse
from app.repositories.device_repository import DeviceRepository


@dataclass(frozen=True)
class DeviceCreated:
    device: DeviceResponse


@dataclass(frozen=True)
class DeviceUpdated:
    device: DeviceResponse


@dataclass(frozen=True)
class DeviceDeleted:
    device_id: UUID


DeviceEvent: TypeAlias = DeviceCreated | DeviceUpdated | DeviceDeleted
EventHandler: TypeAlias = Callable[[DeviceEvent], None]


class EventPublisher:
    def __init__(self) -> None:
        self._handlers: list[EventHandler] = []

    def subscribe(self, handler: EventHandler) -> None:
        self._handlers.append(handler)

    def publish(self, event: DeviceEvent) -> None:
        for handler in self._handlers:
            handler(event)


event_publisher = EventPublisher()


def create_offline_alert(
    repository: DeviceRepository, device_id: UUID
) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} went offline.",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)