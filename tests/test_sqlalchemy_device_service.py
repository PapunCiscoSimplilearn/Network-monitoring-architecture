from uuid import UUID

import pytest

from app.events import EventPublisher
from app.models import DeviceCreate, DeviceSummaryResponse, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def test_sqlalchemy_service_crud_summary_errors_and_alerts(
    sqlite_session_factory,
) -> None:
    with sqlite_session_factory() as session:
        service = DeviceService(
            SQLAlchemyDeviceRepository(session),
            events=EventPublisher(),
        )
        router_payload = DeviceCreate(
            name="router",
            device_type="router",
            ip_address="192.0.2.31",
        )
        router = service.register(router_payload)
        offline_switch = service.register(
            DeviceCreate(
                name="offline switch",
                device_type="switch",
                ip_address="192.0.2.32",
                status="offline",
            )
        )

        assert service.get(router.device_id) == router
        assert service.get_device(router.device_id) == router
        assert service.list() == [router, offline_switch]
        assert service.list_alerts() == []

        with pytest.raises(DeviceAlreadyExistsError):
            service.register(
                router_payload.model_copy(update={"name": "duplicate router"})
            )

        missing_id = UUID(int=0)
        for lookup in (service.get, service.get_device):
            with pytest.raises(DeviceNotFoundError):
                lookup(missing_id)
        with pytest.raises(DeviceNotFoundError):
            service.update_status(missing_id, StatusUpdate(status="offline"))

        service.update_status(router.device_id, StatusUpdate(status="offline"))
        service.update_status(router.device_id, StatusUpdate(status="offline"))

        assert service.get_device_summary() == DeviceSummaryResponse(
            total_devices=2,
            online_count=0,
            offline_count=2,
            device_types=["router", "switch"],
        )
        alerts = service.list_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == router.device_id
        assert alerts[0].message == f"Device {router.device_id} went offline."