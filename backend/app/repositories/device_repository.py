from copy import deepcopy
from datetime import timezone
from uuid import UUID

from app.models import (
    AlertResponse,
    DeviceAlertAnalytics,
    DeviceAnalyticsResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
    StatusUpdate,
)

DEVICE_TYPES = ("router", "switch", "server")


class InMemoryDeviceRepository:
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

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        devices = self.list_devices()
        alerts = self.list_alerts()
        counts_by_type = {
            device_type: {"online": 0, "offline": 0}
            for device_type in DEVICE_TYPES
        }
        alerts_by_device: dict[UUID, list[tuple[int, AlertResponse]]] = {}

        for device in devices:
            counts_by_type[device.device_type][device.status] += 1

        for alert_id, alert in enumerate(alerts, start=1):
            alerts_by_device.setdefault(alert.device_id, []).append((alert_id, alert))

        alert_counts_per_device = [
            DeviceAlertAnalytics(
                device_id=device.device_id,
                device_name=device.name,
                alert_count=len(alerts_by_device.get(device.device_id, [])),
            )
            for device in sorted(devices, key=lambda item: (item.name, str(item.device_id)))
        ]
        repeated_alert_devices = sorted(
            (item for item in alert_counts_per_device if item.alert_count > 1),
            key=lambda item: (-item.alert_count, item.device_name),
        )
        devices_by_id = {device.device_id: device for device in devices}
        latest_by_device: dict[UUID, tuple[int, AlertResponse]] = {}
        for alert_id, alert in enumerate(alerts, start=1):
            current = latest_by_device.get(alert.device_id)
            alert_time = alert.timestamp
            if alert_time.tzinfo is None:
                alert_time = alert_time.replace(tzinfo=timezone.utc)
            current_time = current[1].timestamp if current else None
            if current_time is not None and current_time.tzinfo is None:
                current_time = current_time.replace(tzinfo=timezone.utc)
            if current is None or alert_time > current_time:
                latest_by_device[alert.device_id] = (alert_id, alert)

        latest_alerts = []
        for alert_id, alert in sorted(
            latest_by_device.values(),
            key=lambda item: (item[1].timestamp, item[0]),
            reverse=True,
        )[:5]:
            timestamp = alert.timestamp
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            device = devices_by_id.get(alert.device_id)
            latest_alerts.append(
                LatestAlertAnalytics(
                    alert_id=alert_id,
                    device_id=alert.device_id,
                    device_name=device.name if device else None,
                    message=alert.message,
                    timestamp=timestamp,
                )
            )

        return DeviceAnalyticsResponse(
            total_devices=len(devices),
            online_count=sum(device.status == "online" for device in devices),
            offline_count=sum(device.status == "offline" for device in devices),
            device_type_counts=[
                DeviceTypeAnalytics(
                    device_type=device_type,
                    online_count=counts_by_type[device_type]["online"],
                    offline_count=counts_by_type[device_type]["offline"],
                )
                for device_type in DEVICE_TYPES
            ],
            total_alerts=len(alerts),
            alert_counts_per_device=alert_counts_per_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )

    def delete(self, device_id: UUID) -> bool:
        return self._devices.pop(device_id, None) is not None