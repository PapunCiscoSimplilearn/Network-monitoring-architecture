import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from app.db.database import BACKEND_ROOT, SessionLocal
from app.services.demo_alerts import remove_demo_alerts, seed_demo_alerts


def create_database_backup() -> Path:
    database_path = BACKEND_ROOT / "netpulse.db"
    if not database_path.is_file():
        raise FileNotFoundError(f"SQLite database was not found: {database_path}")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = BACKEND_ROOT / f"netpulse.db.backup-hands-on-7-{timestamp}.sqlite3"
    suffix = 1
    while backup_path.exists():
        backup_path = BACKEND_ROOT / (
            f"netpulse.db.backup-hands-on-7-{timestamp}-{suffix}.sqlite3"
        )
        suffix += 1

    with sqlite3.connect(database_path) as source:
        with sqlite3.connect(backup_path) as backup:
            source.backup(backup)
    return backup_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed or remove only the marked Hands-on 7 demo alerts."
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="remove only alerts whose message begins with [DEMO:H7:",
    )
    args = parser.parse_args()

    backup_path = create_database_backup()
    with SessionLocal() as session:
        if args.cleanup:
            removed_count = remove_demo_alerts(session)
            session.commit()
            print(f"Removed {removed_count} marked demo alerts.")
        else:
            alerts = seed_demo_alerts(session)
            session.commit()
            print(f"Demo alert IDs: {[alert.id for alert in alerts]}")
    print(f"Database backup: {backup_path}")


if __name__ == "__main__":
    main()