from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as temporary_directory:
        database_path = Path(temporary_directory) / "sqlite-crud-demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        session_factory = sessionmaker(bind=engine, expire_on_commit=False)

        try:
            with session_factory() as session:
                device = DeviceRow(
                    device_id=uuid4(),
                    name="crud-demo-router",
                    device_type="router",
                    ip_address="192.0.2.25",
                    status="online",
                )
                session.add(device)
                session.commit()
                print("Create: session.add() inserts the sample device.")

                device_id = device.device_id
                device = session.scalar(
                    select(DeviceRow).where(DeviceRow.device_id == device_id)
                )
                assert device is not None
                print(f"Read: select() retrieves {device.name} ({device.status}).")

                device.status = "offline"
                session.commit()
                print("Update: assigning status and committing changes it to offline.")

                session.delete(device)
                session.commit()
                remaining = session.scalar(
                    select(DeviceRow).where(DeviceRow.device_id == device_id)
                )
                assert remaining is None
                print("Delete: session.delete() removes the sample device.")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()