from copy import deepcopy
from typing import Protocol
from uuid import UUID

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate


class DeviceRepository(Protocol):
    def add_device(self, payload: DeviceCreate) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: UUID) -> DeviceResponse | None: ...

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse | None: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...

    def delete(self, device_id: UUID) -> bool: ...


class InMemoryDeviceRepository(DeviceRepository):
    def __init__(self) -> None:
        self._devices: dict[UUID, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceResponse(**payload.model_dump())
        self._devices[device.device_id] = deepcopy(device)
        return deepcopy(device)

    def list_devices(self) -> list[DeviceResponse]:
        return deepcopy(list(self._devices.values()))

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return deepcopy(device) if device is not None else None

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse | None:
        current = self._devices.get(device_id)
        if current is None:
            return None

        updated = current.model_copy(update={"status": payload.status})
        self._devices[device_id] = deepcopy(updated)
        return deepcopy(updated)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self._alerts.append(deepcopy(alert))
        return deepcopy(alert)

    def list_alerts(self) -> list[AlertResponse]:
        return deepcopy(self._alerts)

    def delete(self, device_id: UUID) -> bool:
        return self._devices.pop(device_id, None) is not None