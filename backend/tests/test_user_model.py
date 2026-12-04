import pytest
from sqlalchemy.exc import IntegrityError

from app.db.models import UserRow
from app.schemas import LoginRequest, UserResponse


def test_user_uniqueness_and_role_constraint(sqlite_session_factory):
    with sqlite_session_factory() as session:
        session.add(UserRow(username='alice', hashed_password='hash', role='admin'))
        session.commit()
        session.add(UserRow(username='alice', hashed_password='another', role='viewer'))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        session.add(UserRow(username='bob', hashed_password='hash', role='other'))
        with pytest.raises(IntegrityError):
            session.commit()


def test_user_response_and_login_repr_do_not_expose_passwords():
    user = UserRow(username='alice', hashed_password='sensitive-hash', role='admin', is_active=True)
    assert UserResponse.model_validate(user).model_dump() == {
        'username': 'alice', 'role': 'admin', 'is_active': True,
    }
    assert 'sensitive-password' not in repr(LoginRequest(username='alice', password='sensitive-password'))