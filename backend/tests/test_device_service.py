import pytest
from datetime import timedelta
from uuid import UUID

from app.models import DeviceCreate, DeviceSummaryResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService


@pytest.fixture(scope="function")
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


def test_empty_device_summary(service_context) -> None:
    _, service = service_context

    assert service.get_device_summary() == DeviceSummaryResponse(
        total_devices=0,
        online_count=0,
        offline_count=0,
        device_types=[],
    )


def test_device_summary_counts_and_sorts_device_types(service_context) -> None:
    _, service = service_context
    for name, device_type, status, ip_address in [
        ("router", "router", "online", "192.0.2.21"),
        ("switch", "switch", "offline", "192.0.2.22"),
        ("server", "server", "online", "192.0.2.23"),
        ("second router", "router", "offline", "192.0.2.24"),
    ]:
        service.register(
            DeviceCreate(
                name=name,
                device_type=device_type,
                status=status,
                ip_address=ip_address,
            )
        )

    assert service.get_device_summary() == DeviceSummaryResponse(
        total_devices=4,
        online_count=2,
        offline_count=2,
        device_types=["router", "server", "switch"],
    )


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
    for lookup in (service.get, service.get_device):
        with pytest.raises(DeviceNotFoundError):
            lookup(UUID(int=0))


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