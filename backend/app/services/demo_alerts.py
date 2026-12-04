from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow

DEMO_ALERT_PREFIX = "[DEMO:H7:"
DEMO_ALERT_SPECS = (
    (
        "Chennai-Edge-Router",
        "[DEMO:H7:chennai-repeat-1] Link utilization exceeded the review threshold.",
    ),
    (
        "Chennai-Edge-Router",
        "[DEMO:H7:chennai-repeat-2] Packet loss detected during analytics verification.",
    ),
    (
        "Cisco-Core-Router-01",
        "[DEMO:H7:cisco-router-1] Interface latency warning for analytics verification.",
    ),
    (
        "Cisco-Edge-Switch-01",
        "[DEMO:H7:cisco-switch-1] Port error warning for analytics verification.",
    ),
)


def seed_demo_alerts(session: Session) -> list[AlertRow]:
    target_names = {device_name for device_name, _ in DEMO_ALERT_SPECS}
    devices = session.scalars(
        select(DeviceRow).where(DeviceRow.name.in_(target_names))
    ).all()
    devices_by_name = {device.name: device for device in devices}
    missing_names = sorted(target_names - devices_by_name.keys())
    if missing_names:
        raise ValueError(
            "Cannot seed demo alerts; required existing devices were not found: "
            + ", ".join(missing_names)
        )

    messages = [message for _, message in DEMO_ALERT_SPECS]
    existing_messages = set(
        session.scalars(select(AlertRow.message).where(AlertRow.message.in_(messages)))
    )
    timestamp = datetime.now(timezone.utc)
    for index, (device_name, message) in enumerate(DEMO_ALERT_SPECS):
        if message in existing_messages:
            continue
        session.add(
            AlertRow(
                device_id=devices_by_name[device_name].device_id,
                message=message,
                timestamp=timestamp + timedelta(microseconds=index),
            )
        )

    session.flush()
    return session.scalars(
        select(AlertRow)
        .where(AlertRow.message.in_(messages))
        .order_by(AlertRow.id)
    ).all()


def remove_demo_alerts(session: Session) -> int:
    result = session.execute(
        delete(AlertRow).where(AlertRow.message.like(f"{DEMO_ALERT_PREFIX}%"))
    )
    return int(result.rowcount or 0)