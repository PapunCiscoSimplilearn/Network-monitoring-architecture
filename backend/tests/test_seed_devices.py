from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from scripts import seed_devices as seed_script


def test_seed_script_is_idempotent_and_preserves_existing_devices(
    sqlite_session_factory, monkeypatch
) -> None:
    engine = sqlite_session_factory.kw["bind"]
    monkeypatch.setattr(seed_script, "engine", engine)
    monkeypatch.setattr(seed_script, "SessionLocal", sqlite_session_factory)

    with sqlite_session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        original = repository.add_device(
            DeviceCreate(
                name="Existing Device",
                device_type="router",
                ip_address="192.0.2.99",
                status="offline",
            )
        )
        session.commit()

    assert seed_script.seed_devices() == (15, 0)
    assert seed_script.seed_devices() == (0, 15)

    with sqlite_session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        devices = repository.list_devices()

    assert len(devices) == 16
    preserved = next(device for device in devices if device.device_id == original.device_id)
    assert preserved.name == "Existing Device"
    assert str(preserved.ip_address) == "192.0.2.99"
    assert preserved.status == "offline"
    assert sum(device.status == "offline" for device in devices) == 5