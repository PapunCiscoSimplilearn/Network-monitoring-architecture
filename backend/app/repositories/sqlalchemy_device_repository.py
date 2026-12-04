from datetime import timezone
from uuid import UUID

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    AlertResponse,
    DeviceAlertAnalytics,
    DeviceAnalyticsResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
    StatusUpdate,
)

DEVICE_TYPES = ("router", "switch", "server")


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, payload: DeviceCreate) -> DeviceResponse:
        row = DeviceRow(
            device_id=payload.device_id,
            name=payload.name,
            device_type=payload.device_type,
            ip_address=str(payload.ip_address),
            status=payload.status,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_device_response(row)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self._session.scalars(select(DeviceRow)).all()
        return [self._to_device_response(row) for row in rows]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._to_device_response(row) if row is not None else None

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None

        row.status = payload.status
        self._session.flush()
        return self._to_device_response(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        row = AlertRow(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_alert_response(row)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [self._to_alert_response(row) for row in rows]

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        total, online, offline = self._session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.sum(case((DeviceRow.status == "online", 1), else_=0)),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)),
            )
        ).one()

        grouped_rows = self._session.execute(
            select(
                DeviceRow.device_type,
                func.sum(case((DeviceRow.status == "online", 1), else_=0)).label(
                    "online_count"
                ),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)).label(
                    "offline_count"
                ),
            )
            .where(
                and_(
                    DeviceRow.device_type.in_(DEVICE_TYPES),
                    or_(
                        DeviceRow.status == "online",
                        DeviceRow.status == "offline",
                    ),
                )
            )
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()
        grouped_by_type = {
            row.device_type: (int(row.online_count or 0), int(row.offline_count or 0))
            for row in grouped_rows
        }
        device_type_counts = [
            DeviceTypeAnalytics(
                device_type=device_type,
                online_count=grouped_by_type.get(device_type, (0, 0))[0],
                offline_count=grouped_by_type.get(device_type, (0, 0))[1],
            )
            for device_type in DEVICE_TYPES
        ]

        alert_counts = (
            select(
                AlertRow.device_id.label("device_id"),
                func.count(AlertRow.id).label("alert_count"),
            )
            .group_by(AlertRow.device_id)
            .subquery()
        )
        alert_count_rows = self._session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.coalesce(alert_counts.c.alert_count, 0).label("alert_count"),
            )
            .outerjoin(
                alert_counts,
                DeviceRow.device_id == alert_counts.c.device_id,
            )
            .order_by(DeviceRow.name, DeviceRow.device_id)
        ).all()
        alert_counts_per_device = [
            DeviceAlertAnalytics(
                device_id=row.device_id,
                device_name=row.name,
                alert_count=int(row.alert_count),
            )
            for row in alert_count_rows
        ]

        repeated_rows = self._session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, DeviceRow.device_id == AlertRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.name)
        ).all()
        repeated_alert_devices = [
            DeviceAlertAnalytics(
                device_id=row.device_id,
                device_name=row.name,
                alert_count=int(row.alert_count),
            )
            for row in repeated_rows
        ]

        latest_alerts_subquery = (
            select(
                AlertRow.id.label("alert_id"),
                func.row_number()
                .over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                )
                .label("alert_rank"),
            )
            .subquery()
        )
        latest_rows = self._session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(
                latest_alerts_subquery,
                latest_alerts_subquery.c.alert_id == AlertRow.id,
            )
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(latest_alerts_subquery.c.alert_rank == 1)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(5)
        ).all()
        latest_alerts = [
            LatestAlertAnalytics(
                alert_id=row.id,
                device_id=row.device_id,
                device_name=row.name,
                message=row.message,
                timestamp=(
                    row.timestamp.replace(tzinfo=timezone.utc)
                    if row.timestamp.tzinfo is None
                    else row.timestamp
                ),
            )
            for row in latest_rows
        ]

        total_alerts = self._session.scalar(select(func.count(AlertRow.id)))
        return DeviceAnalyticsResponse(
            total_devices=int(total or 0),
            online_count=int(online or 0),
            offline_count=int(offline or 0),
            device_type_counts=device_type_counts,
            total_alerts=int(total_alerts or 0),
            alert_counts_per_device=alert_counts_per_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )

    def delete(self, device_id: UUID) -> bool:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return False

        self._session.delete(row)
        self._session.flush()
        return True

    @staticmethod
    def _to_device_response(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    @staticmethod
    def _to_alert_response(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=timestamp,
        )