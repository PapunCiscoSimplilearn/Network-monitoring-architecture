import pytest
from datetime import timedelta
from uuid import UUID

from app.models import DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService


@pytest.fixture
def service_context() -> tuple[InMemoryDeviceRepository, DeviceService]:
    repository = InMemoryDeviceRepository()
    return repository, DeviceService(repository)


def test_registration(service_context) -> None:
    repository, service = service_context
    device = service.register(
        DeviceCreate(name="router", device_type="router", ip_address="192.0.2.1")
    )

    assert repository.get_device(device.device_id) == device
    assert service.list() == [device]


def test_duplicate_registration_raises_device_already_exists(service_context) -> None:
    _, service = service_context
    device = service.register(
        DeviceCreate(name="router", device_type="router", ip_address="192.0.2.1")
    )

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(
            DeviceCreate(
                device_id=device.device_id,
                name="another router",
                device_type="router",
                ip_address="192.0.2.2",
            )
        )


def test_missing_device_raises_device_not_found(service_context) -> None:
    _, service = service_context
    with pytest.raises(DeviceNotFoundError):
        service.get(UUID(int=0))


def test_initial_offline_registration_does_not_create_alert(service_context) -> None:
    _, service = service_context
    device = service.register(
        DeviceCreate(
            name="offline server",
            device_type="server",
            ip_address="192.0.2.10",
            status="offline",
        )
    )

    assert device.status == "offline"
    assert service.list_alerts() == []

def test_online_to_offline_transition_creates_one_alert(service_context) -> None:
    _, service = service_context
    device = service.register(
        DeviceCreate(name="switch", device_type="switch", ip_address="192.0.2.11")
    )
    service.update_status(device.device_id, StatusUpdate(status="offline"))

    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id
    assert alerts[0].message == f"Device {device.device_id} went offline."
    assert alerts[0].timestamp.utcoffset() == timedelta(0)


def test_repeated_offline_update_keeps_one_alert(service_context) -> None:
    _, service = service_context
    device = service.register(
        DeviceCreate(name="switch", device_type="switch", ip_address="192.0.2.12")
    )

    service.update_status(device.device_id, StatusUpdate(status="offline"))
    service.update_status(device.device_id, StatusUpdate(status="offline"))

    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id