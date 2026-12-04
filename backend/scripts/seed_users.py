import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


def seed_users(session: Session, admin_password: str, viewer_password: str) -> tuple[int, int]:
    if any(len(password) < 12 or len(password) > 1024 for password in (admin_password, viewer_password)):
        raise ValueError("Both demo passwords must be between 12 and 1024 characters.")
    created = 0
    for username, role, password in (
        ("admin", "admin", admin_password), ("viewer", "viewer", viewer_password)
    ):
        if session.scalar(select(UserRow.id).where(UserRow.username == username)) is None:
            session.add(UserRow(username=username, hashed_password=hash_password(password), role=role, is_active=True))
            created += 1
    session.flush()
    return created, 2 - created


def main() -> None:
    admin_password = os.getenv("DEMO_ADMIN_PASSWORD", "")
    viewer_password = os.getenv("DEMO_VIEWER_PASSWORD", "")
    if any(len(password) < 12 or len(password) > 1024 for password in (admin_password, viewer_password)):
        raise SystemExit("Set DEMO_ADMIN_PASSWORD and DEMO_VIEWER_PASSWORD locally (12-1024 characters each).")
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as session:
        created, existing = seed_users(session, admin_password, viewer_password)
    print(f"Created: {created}; existing: {existing}")


if __name__ == "__main__":
    main()