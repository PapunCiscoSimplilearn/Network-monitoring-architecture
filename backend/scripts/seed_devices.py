import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import Base, SessionLocal, engine
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService

DEMO_DEVICES = (
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
)


def seed_devices() -> tuple[int, int]:
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    inserted = 0
    skipped = 0

    try:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        existing_devices = repository.list_devices()
        existing_names = {device.name for device in existing_devices}
        existing_ips = {str(device.ip_address) for device in existing_devices}

        for name, device_type, ip_address, status in DEMO_DEVICES:
            if name in existing_names or ip_address in existing_ips:
                skipped += 1
                continue

            service.register(
                DeviceCreate(
                    name=name,
                    device_type=device_type,
                    ip_address=ip_address,
                    status=status,
                )
            )
            existing_names.add(name)
            existing_ips.add(ip_address)
            inserted += 1

        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()

    return inserted, skipped


def main() -> None:
    inserted, skipped = seed_devices()
    print(f"Inserted {inserted} demo devices; skipped {skipped} existing devices.")


if __name__ == "__main__":
    main()