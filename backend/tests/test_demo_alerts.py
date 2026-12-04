from datetime import datetime, timezone
from uuid import UUID

import pytest
from sqlalchemy import select

from app.db.models import AlertRow, DeviceRow
from app.services.demo_alerts import remove_demo_alerts, seed_demo_alerts


@pytest.fixture
def demo_alert_devices(sqlite_session_factory):
    with sqlite_session_factory() as session:
        session.add_all(
            [
                DeviceRow(
                    device_id=UUID(int=101),
                    name="Chennai-Edge-Router",
                    device_type="router",
                    ip_address="192.0.2.101",
                    status="online",
                ),
                DeviceRow(
                    device_id=UUID(int=102),
                    name="Cisco-Core-Router-01",
                    device_type="router",
                    ip_address="192.0.2.102",
                    status="online",
                ),
                DeviceRow(
                    device_id=UUID(int=103),
                    name="Cisco-Edge-Switch-01",
                    device_type="switch",
                    ip_address="192.0.2.103",
                    status="online",
                ),
            ]
        )
        session.add(
            AlertRow(
                device_id=UUID(int=102),
                message="Existing learner alert",
                timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            )
        )
        session.commit()
    return sqlite_session_factory


def test_demo_alert_seed_is_idempotent_and_cleanup_is_scoped(demo_alert_devices) -> None:
    with demo_alert_devices() as session:
        first_run = seed_demo_alerts(session)
        session.commit()
        first_ids = [alert.id for alert in first_run]

        second_run = seed_demo_alerts(session)
        session.commit()
        second_ids = [alert.id for alert in second_run]
        all_alerts = session.scalars(select(AlertRow).order_by(AlertRow.id)).all()

        assert len(first_ids) == 4
        assert second_ids == first_ids
        assert len(all_alerts) == 5
        assert sum(alert.message.startswith("[DEMO:H7:") for alert in all_alerts) == 4
        assert sum(alert.message == "Existing learner alert" for alert in all_alerts) == 1

        assert remove_demo_alerts(session) == 4
        session.commit()
        remaining = session.scalars(select(AlertRow)).all()
        assert len(remaining) == 1
        assert remaining[0].message == "Existing learner alert"
        assert remove_demo_alerts(session) == 0


def test_demo_alert_seed_requires_existing_devices(sqlite_session_factory) -> None:
    with sqlite_session_factory() as session:
        with pytest.raises(ValueError, match="required existing devices"):
            seed_demo_alerts(session)
        assert session.scalars(select(AlertRow)).all() == []