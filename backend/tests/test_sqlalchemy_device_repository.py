from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import database
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.events import EventPublisher
from app.services.device_service import DeviceService


@pytest.fixture
def repository_session(sqlite_session_factory):
    session = sqlite_session_factory()
    try:
        yield SQLAlchemyDeviceRepository(session), session
    finally:
        session.close()


@pytest.fixture
def transaction_session_factory(sqlite_session_factory, monkeypatch):
    session_factory = sqlite_session_factory
    monkeypatch.setattr(database, "SessionLocal", session_factory)
    return session_factory


def test_repository_implements_device_and_alert_operations(repository_session) -> None:
    repository, session = repository_session
    payload = DeviceCreate(
        name="router",
        device_type="router",
        ip_address="192.0.2.1",
    )

    device = repository.add_device(payload)

    assert device == DeviceResponse(
        device_id=payload.device_id,
        name="router",
        device_type="router",
        ip_address="192.0.2.1",
        status="online",
    )
    assert repository.get_device(device.device_id) == device
    assert repository.list_devices() == [device]

    updated = repository.update_status(
        device.device_id, StatusUpdate(status="offline")
    )
    assert updated is not None
    assert updated.status == "offline"
    assert repository.update_status(uuid4(), StatusUpdate(status="offline")) is None

    alert = AlertResponse(
        device_id=device.device_id,
        message=f"Device {device.device_id} went offline.",
        timestamp=datetime.now(timezone.utc),
    )
    assert repository.save_alert(alert) == alert
    assert repository.list_alerts() == [alert]

    assert repository.delete(device.device_id) is True
    assert repository.delete(device.device_id) is False
    assert repository.get_device(device.device_id) is None

    session.rollback()
    assert repository.list_devices() == []
    assert repository.list_alerts() == []


def test_repository_uses_existing_orm_tables(repository_session) -> None:
    repository, session = repository_session

    assert isinstance(repository, SQLAlchemyDeviceRepository)
    assert {"devices", "alerts"} <= set(Base.metadata.tables)
    assert DeviceRow.__tablename__ == "devices"
    assert AlertRow.__tablename__ == "alerts"
    assert isinstance(session, Session)


def test_offline_transition_commits_device_and_single_alert_together(
    transaction_session_factory,
) -> None:
    with transaction_session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        device = repository.add_device(
            DeviceCreate(
                name="router",
                device_type="router",
                ip_address="192.0.2.10",
            )
        )
        session.commit()
        device_id = device.device_id

    unit_of_work = database.get_session()
    session = next(unit_of_work)
    service = DeviceService(
        SQLAlchemyDeviceRepository(session),
        events=EventPublisher(),
    )

    updated = service.update_status(
        device_id,
        StatusUpdate(status="offline"),
    )
    assert updated.status == "offline"

    with pytest.raises(StopIteration):
        next(unit_of_work)

    with transaction_session_factory() as verification_session:
        persisted_device = verification_session.get(DeviceRow, device_id)
        persisted_alerts = verification_session.scalars(select(AlertRow)).all()

    assert persisted_device is not None
    assert persisted_device.status == "offline"
    assert len(persisted_alerts) == 1
    assert persisted_alerts[0].device_id == device_id


def test_failure_after_status_and_alert_staging_rolls_back_both(
    transaction_session_factory,
) -> None:
    with transaction_session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        device = repository.add_device(
            DeviceCreate(
                name="switch",
                device_type="switch",
                ip_address="192.0.2.11",
            )
        )
        session.commit()
        device_id = device.device_id

    unit_of_work = database.get_session()
    session = next(unit_of_work)
    service = DeviceService(
        SQLAlchemyDeviceRepository(session),
        events=EventPublisher(),
    )
    service.update_status(device_id, StatusUpdate(status="offline"))

    staged_device = session.get(DeviceRow, device_id)
    staged_alerts = session.scalars(select(AlertRow)).all()
    assert staged_device is not None and staged_device.status == "offline"
    assert len(staged_alerts) == 1

    with pytest.raises(RuntimeError, match="injected request failure"):
        unit_of_work.throw(RuntimeError("injected request failure"))

    with transaction_session_factory() as verification_session:
        persisted_device = verification_session.get(DeviceRow, device_id)
        persisted_alerts = verification_session.scalars(select(AlertRow)).all()

    assert persisted_device is not None
    assert persisted_device.status == "online"
    assert persisted_alerts == []