from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeAlias
from uuid import UUID

from app.models import DeviceResponse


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