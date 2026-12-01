from app.events import DeviceCreated, DeviceDeleted, DeviceUpdated, EventPublisher
from app.models import AlertResponse, DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService


def test_device_lifecycle_emits_events() -> None:
    published = []
    events = EventPublisher()
    events.subscribe(published.append)
    service = DeviceService(InMemoryDeviceRepository(), events)

    device = service.create_device(
        DeviceCreate(name="router", device_type="router", ip_address="192.0.2.1")
    )
    updated = service.update_device(device.device_id, StatusUpdate(status="offline"))

    assert updated is not None
    assert updated.status == "offline"
    assert service.delete_device(device.device_id)
    assert service.get_device(device.device_id) is None
    assert [type(event) for event in published] == [DeviceCreated, DeviceUpdated, DeviceDeleted]


def test_device_create_defaults_to_online_and_validates_ipv4() -> None:
    device = DeviceCreate(name="router", device_type="router", ip_address="192.0.2.1")

    assert device.status == "online"
    assert str(device.ip_address) == "192.0.2.1"


def test_device_create_rejects_ipv6() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        DeviceCreate(name="router", device_type="router", ip_address="2001:db8::1")


def test_repository_copies_devices_and_alerts_and_is_instance_scoped() -> None:
    repository = InMemoryDeviceRepository()
    other_repository = InMemoryDeviceRepository()
    device = repository.add_device(
        DeviceCreate(name="router", device_type="router", ip_address="192.0.2.1")
    )
    alert = AlertResponse(
        device_id=device.device_id,
        message="Device unreachable",
        timestamp="2026-12-01T00:00:00Z",
    )

    repository.save_alert(alert)
    alert.message = "Changed by caller"
    listed_alerts = repository.list_alerts()
    listed_alerts[0].message = "Changed in returned list"

    devices = repository.list_devices()
    devices.clear()

    assert repository.get_device(device.device_id) is not None
    assert repository.list_alerts()[0].message == "Device unreachable"
    assert other_repository.list_devices() == []
    assert other_repository.list_alerts() == []