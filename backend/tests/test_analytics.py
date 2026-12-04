from datetime import datetime, timezone
from uuid import UUID

from app.db.models import AlertRow, DeviceRow
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def _add_device(session, device_id: int, name: str, device_type: str, status: str) -> UUID:
    identifier = UUID(int=device_id)
    session.add(
        DeviceRow(
            device_id=identifier,
            name=name,
            device_type=device_type,
            ip_address=f"192.0.2.{device_id}",
            status=status,
        )
    )
    return identifier


def _add_alert(session, device_id: UUID, message: str, day: int) -> None:
    session.add(
        AlertRow(
            device_id=device_id,
            message=message,
            timestamp=datetime(2026, 1, day, tzinfo=timezone.utc),
        )
    )


def test_analytics_returns_zeroed_groups_for_empty_database(sqlite_session_factory) -> None:
    with sqlite_session_factory() as session:
        analytics = SQLAlchemyDeviceRepository(session).get_device_analytics()

    assert analytics.total_devices == 0
    assert analytics.online_count == 0
    assert analytics.offline_count == 0
    assert [
        (item.device_type, item.online_count, item.offline_count)
        for item in analytics.device_type_counts
    ] == [("router", 0, 0), ("switch", 0, 0), ("server", 0, 0)]
    assert analytics.total_alerts == 0
    assert analytics.alert_counts_per_device == []
    assert analytics.repeated_alert_devices == []
    assert analytics.latest_alerts == []


def test_analytics_groups_counts_joins_and_orders_latest_alerts(
    sqlite_session_factory,
) -> None:
    with sqlite_session_factory() as session:
        repeated_id = _add_device(session, 1, "Alpha Router", "router", "online")
        no_alert_id = _add_device(session, 2, "Beta Router", "router", "offline")
        single_alert_id = _add_device(session, 3, "Gamma Switch", "switch", "offline")
        _add_alert(session, repeated_id, "Older router alert", 1)
        _add_alert(session, repeated_id, "Latest router alert", 2)
        _add_alert(session, single_alert_id, "Switch alert", 3)
        session.flush()

        analytics = SQLAlchemyDeviceRepository(session).get_device_analytics()

    assert (analytics.total_devices, analytics.online_count, analytics.offline_count) == (
        3,
        1,
        2,
    )
    assert [
        (item.device_type, item.online_count, item.offline_count)
        for item in analytics.device_type_counts
    ] == [("router", 1, 1), ("switch", 0, 1), ("server", 0, 0)]
    assert analytics.total_alerts == 3
    assert {item.device_id: item.alert_count for item in analytics.alert_counts_per_device} == {
        repeated_id: 2,
        no_alert_id: 0,
        single_alert_id: 1,
    }
    assert [(item.device_id, item.alert_count) for item in analytics.repeated_alert_devices] == [
        (repeated_id, 2)
    ]
    assert [item.message for item in analytics.latest_alerts] == [
        "Switch alert",
        "Latest router alert",
    ]
    assert [item.device_name for item in analytics.latest_alerts] == [
        "Gamma Switch",
        "Alpha Router",
    ]