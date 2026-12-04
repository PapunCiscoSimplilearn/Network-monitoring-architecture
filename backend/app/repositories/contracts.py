from typing import Protocol
from uuid import UUID

from app.models import (
    AlertResponse,
    DeviceAnalyticsResponse,
    DeviceCreate,
    DeviceResponse,
    StatusUpdate,
)


class DeviceRepository(Protocol):
    def add_device(self, payload: DeviceCreate) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: UUID) -> DeviceResponse | None: ...

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse | None: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...

    def get_device_analytics(self) -> DeviceAnalyticsResponse: ...

    def delete(self, device_id: UUID) -> bool: ...