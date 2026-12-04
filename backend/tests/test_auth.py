from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth import get_current_user
from app.config import get_jwt_secret
from app.db.database import get_session
from app.db.models import UserRow
from app.main import app
from app.security import create_access_token, hash_password, verify_password
from scripts.seed_users import seed_users


@pytest.fixture
def auth_client(sqlite_session_factory, monkeypatch):
    monkeypatch.setenv('JWT_SECRET_KEY', 'test-signing-key-with-at-least-32-characters')
    get_jwt_secret.cache_clear()
    with sqlite_session_factory.begin() as session:
        session.add_all([
            UserRow(username='admin', hashed_password=hash_password('admin-password'), role='admin'),
            UserRow(username='viewer', hashed_password=hash_password('viewer-password'), role='viewer'),
        ])

    def override_session():
        with sqlite_session_factory() as session:
            try:
                yield session
                session.commit()
            except BaseException:
                session.rollback()
                raise

    @asynccontextmanager
    async def isolated_lifespan(_app):
        yield

    original_lifespan = app.router.lifespan_context
    app.router.lifespan_context = isolated_lifespan
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides.pop(get_current_user, None)
    try:
        with TestClient(app) as client:
            yield client, sqlite_session_factory
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.router.lifespan_context = original_lifespan
        get_jwt_secret.cache_clear()


def login(client, username, password):
    return client.post('/auth/login', json={'username': username, 'password': password})


def auth_header(client, username, password):
    response = login(client, username, password)
    assert response.status_code == 200
    return {'Authorization': f"Bearer {response.json()['access_token']}"}


def test_login_and_safe_profile(auth_client):
    client, _ = auth_client
    headers = auth_header(client, 'admin', 'admin-password')
    response = client.get('/auth/me', headers=headers)
    assert response.json() == {'username': 'admin', 'role': 'admin', 'is_active': True}
    for username, password in [('admin', 'wrong'), ('unknown', 'wrong')]:
        response = login(client, username, password)
        assert response.status_code == 401
        assert response.headers['www-authenticate'] == 'Bearer'
    response = client.post('/auth/login', json={'username': '', 'password': 'private-password'})
    assert response.status_code == 422
    assert 'private-password' not in response.text


def test_protected_routes_and_roles(auth_client):
    client, _ = auth_client
    for path in ['/devices', '/devices/summary', '/alerts', '/analytics/devices', '/auth/me']:
        assert client.get(path).status_code == 401
    assert client.get('/health').status_code == 200
    viewer = auth_header(client, 'viewer', 'viewer-password')
    admin = auth_header(client, 'admin', 'admin-password')
    for path in ['/devices', '/alerts', '/analytics/devices']:
        assert client.get(path, headers=viewer).status_code == 200
    payload = {'name': 'isolated-router', 'device_type': 'router', 'ip_address': '10.0.0.1'}
    assert client.post('/devices', json=payload, headers=viewer).status_code == 403
    response = client.post('/devices', json=payload, headers=admin)
    assert response.status_code == 201
    device_id = response.json()['device_id']
    assert client.get(f'/devices/{device_id}/probe', headers=viewer).status_code == 200
    assert client.patch(f'/devices/{device_id}/status', json={'status': 'offline'}, headers=viewer).status_code == 403
    assert client.patch(f'/devices/{device_id}/status', json={'status': 'offline'}, headers=admin).status_code == 200
    assert client.post('/devices', json={**payload, 'ip_address': 'bad'}, headers=admin).status_code == 422


def test_invalid_expired_tampered_inactive_and_deleted_tokens(auth_client):
    client, factory = auth_client
    now = datetime.now(timezone.utc)
    expired = jwt.encode({'sub': '1', 'iat': now - timedelta(hours=1), 'exp': now - timedelta(minutes=1)},
                         get_jwt_secret(), algorithm='HS256')
    wrong_signature = jwt.encode({'sub': '1', 'iat': now, 'exp': now + timedelta(minutes=1)},
                                 'different-secret-with-at-least-32-characters', algorithm='HS256')
    missing_claim = jwt.encode({'sub': '1', 'exp': now + timedelta(minutes=1)}, get_jwt_secret(), algorithm='HS256')
    for token in ['bad-token', expired, wrong_signature, missing_claim]:
        assert client.get('/auth/me', headers={'Authorization': f'Bearer {token}'}).status_code == 401
    with factory.begin() as session:
        viewer = session.scalar(select(UserRow).where(UserRow.username == 'viewer'))
        token = create_access_token(viewer.id)
        viewer.is_active = False
    assert client.get('/auth/me', headers={'Authorization': f'Bearer {token}'}).status_code == 401
    assert login(client, 'viewer', 'viewer-password').status_code == 401
    with factory.begin() as session:
        session.delete(session.scalar(select(UserRow).where(UserRow.username == 'viewer')))
    assert client.get('/auth/me', headers={'Authorization': f'Bearer {token}'}).status_code == 401


def test_current_role_is_checked_on_every_request(auth_client):
    client, factory = auth_client
    headers = auth_header(client, 'admin', 'admin-password')
    with factory.begin() as session:
        session.scalar(select(UserRow).where(UserRow.username == 'admin')).role = 'viewer'
    assert client.post('/devices', headers=headers, json={}).status_code == 403


def test_headers_cors_and_malformed_hash(auth_client):
    client, _ = auth_client
    response = client.get('/health')
    assert response.headers['x-content-type-options'] == 'nosniff'
    assert response.headers['x-frame-options'] == 'DENY'
    assert response.headers['referrer-policy'] == 'strict-origin-when-cross-origin'
    for origin in ['http://localhost:5173', 'http://127.0.0.1:5173']:
        response = client.options('/devices', headers={'Origin': origin, 'Access-Control-Request-Method': 'GET',
                                                       'Access-Control-Request-Headers': 'authorization'})
        assert response.headers['access-control-allow-origin'] == origin
    response = client.options('/devices', headers={'Origin': 'http://untrusted.example',
                                                   'Access-Control-Request-Method': 'GET'})
    assert 'access-control-allow-origin' not in response.headers
    assert not verify_password('password', 'not-a-valid-hash')


def test_seed_idempotency_and_preserves_existing(sqlite_session_factory):
    with sqlite_session_factory.begin() as session:
        session.add(UserRow(username='admin', hashed_password='existing-hash', role='viewer', is_active=False))
    with sqlite_session_factory.begin() as session:
        assert seed_users(session, 'admin-password-long', 'viewer-password-long') == (1, 1)
    with sqlite_session_factory.begin() as session:
        assert seed_users(session, 'changed-admin-password', 'changed-viewer-password') == (0, 2)
        admin = session.scalar(select(UserRow).where(UserRow.username == 'admin'))
        assert (admin.hashed_password, admin.role, admin.is_active) == ('existing-hash', 'viewer', False)
        viewer = session.scalar(select(UserRow).where(UserRow.username == 'viewer'))
        assert verify_password('viewer-password-long', viewer.hashed_password)
        assert not verify_password('changed-viewer-password', viewer.hashed_password)


def test_seed_rejects_short_passwords(sqlite_session_factory):
    with sqlite_session_factory() as session, pytest.raises(ValueError):
        seed_users(session, 'short', 'viewer-password-long')