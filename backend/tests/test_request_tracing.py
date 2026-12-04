import io
import json
import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import pytest
import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from structlog.stdlib import ProcessorFormatter

from app.db import models as _models
from app.auth import get_current_user
from app.db.database import Base, get_session
from app.logging_config import configure_logging
from app.main import app


@pytest.fixture
def client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'request-tracing.sqlite'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_session():
        session = factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    @asynccontextmanager
    async def isolated_lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield

    original_lifespan = app.router.lifespan_context
    app.router.lifespan_context = isolated_lifespan
    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_current_user] = lambda: _models.UserRow(
        username="test-admin", hashed_password="unused", role="admin", is_active=True
    )
    configure_logging()
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(get_current_user, None)
        app.router.lifespan_context = original_lifespan
        engine.dispose()


@pytest.fixture
def log_output():
    configure_logging()
    app_logger = logging.getLogger("netpulse")
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(
        ProcessorFormatter(processor=structlog.processors.JSONRenderer())
    )
    app_logger.addHandler(handler)
    try:
        yield output
    finally:
        app_logger.removeHandler(handler)


def json_events(output: str) -> list[dict[str, object]]:
    records = []
    for line in output.splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def test_request_ids_are_generated_validated_and_logged(client, log_output) -> None:
    generated_response = client.get("/health")
    generated_id = generated_response.headers["X-Request-ID"]
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}", generated_id)

    supplied_response = client.get(
        "/health", headers={"X-Request-ID": "lab-trace-101"}
    )
    assert supplied_response.headers["X-Request-ID"] == "lab-trace-101"

    invalid_response = client.get(
        "/health", headers={"X-Request-ID": "not a safe id"}
    )
    invalid_replacement = invalid_response.headers["X-Request-ID"]
    assert invalid_replacement != "not a safe id"
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}", invalid_replacement)

    events = json_events(log_output.getvalue())
    completed = [
        event for event in events if event.get("event") == "request_completed"
    ]
    assert len(completed) == 3
    assert completed[0]["request_id"] == generated_id
    assert completed[1]["request_id"] == "lab-trace-101"
    assert completed[2]["request_id"] == invalid_replacement
    assert completed[1]["method"] == "GET"
    assert completed[1]["path"] == "/health"
    assert completed[1]["status_code"] == 200
    assert isinstance(completed[1]["duration_ms"], (int, float))
    assert completed[1]["level"] == "info"
    assert "timestamp" in completed[1]


def test_device_workflow_correlates_events_and_creates_one_alert(client, log_output) -> None:
    device_id = UUID("2219d248-5916-4c9f-b479-c9fc88068125")
    payload = {
        "device_id": str(device_id),
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.41",
        "status": "online",
    }
    created = client.post(
        "/devices", json=payload, headers={"X-Request-ID": "create-401"}
    )
    assert created.status_code == 201

    updated = client.patch(
        f"/devices/{device_id}/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )
    assert updated.status_code == 200
    assert updated.headers["X-Request-ID"] == "lab-trace-401"

    events = json_events(log_output.getvalue())
    registration_events = {
        event.get("event"): event
        for event in events
        if event.get("event")
        in {"device_registration_requested", "device_registered"}
    }
    assert (
        registration_events["device_registration_requested"]["request_id"]
        == "create-401"
    )
    assert registration_events["device_registered"]["request_id"] == "create-401"

    workflow_events = [
        event
        for event in events
        if event.get("event") in {"device_status_changed", "offline_alert_created"}
    ]
    assert {event["event"] for event in workflow_events} == {
        "device_status_changed",
        "offline_alert_created",
    }
    assert all(event["request_id"] == "lab-trace-401" for event in workflow_events)
    assert all(event["device_id"] == str(device_id) for event in workflow_events)

    log_output.seek(0)
    log_output.truncate(0)
    repeated = client.patch(
        f"/devices/{device_id}/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "repeat-401"},
    )
    alerts = client.get("/alerts")
    assert repeated.status_code == 200
    assert alerts.status_code == 200
    assert len(alerts.json()) == 1
    repeat_events = json_events(log_output.getvalue())
    assert not any(
        event.get("event") == "offline_alert_created" for event in repeat_events
    )


def test_device_list_filters_pagination_and_validation(client) -> None:
    devices = [
        {
            "device_id": str(UUID(int=3)),
            "name": "Office Switch",
            "device_type": "switch",
            "ip_address": "192.0.2.53",
            "status": "online",
        },
        {
            "device_id": str(UUID(int=1)),
            "name": "Cisco-Core-Router-01",
            "device_type": "router",
            "ip_address": "192.0.2.51",
            "status": "online",
        },
        {
            "device_id": str(UUID(int=2)),
            "name": "Branch Server",
            "device_type": "server",
            "ip_address": "192.0.2.52",
            "status": "offline",
        },
    ]
    for device in devices:
        assert client.post("/devices", json=device).status_code == 201

    assert len(client.get("/devices").json()) == 3
    offline = client.get("/devices", params={"status": "offline"}).json()
    assert [device["name"] for device in offline] == ["Branch Server"]
    routers = client.get("/devices", params={"device_type": "router"}).json()
    assert [device["name"] for device in routers] == ["Cisco-Core-Router-01"]
    matches = client.get("/devices", params={"search": "Cisco"}).json()
    assert [device["name"] for device in matches] == ["Cisco-Core-Router-01"]

    page = client.get("/devices", params={"limit": 1, "offset": 1}).json()
    assert [device["device_id"] for device in page] == [str(UUID(int=2))]
    default_page = client.get("/devices", params={"offset": 1}).json()
    assert [device["device_id"] for device in default_page] == [
        str(UUID(int=2)),
        str(UUID(int=3)),
    ]

    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        assert client.get("/devices", params=params).status_code == 422


def test_domain_errors_keep_status_and_log_one_safe_warning(client, log_output) -> None:
    missing_id = UUID(int=0)
    response = client.get(
        f"/devices/{missing_id}", headers={"X-Request-ID": "missing-404"}
    )

    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "missing-404"
    events = json_events(log_output.getvalue())
    warnings = [event for event in events if event.get("level") == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "domain_error"
    assert warnings[0]["error_type"] == "DeviceNotFoundError"
    assert warnings[0]["device_id"] == str(missing_id)
    assert warnings[0]["request_id"] == "missing-404"


def test_duplicate_device_keeps_409_and_logs_one_warning(client, log_output) -> None:
    device_id = UUID("ad0818be-62df-4ae3-aa45-4c0cfb7d6a00")
    payload = {
        "device_id": str(device_id),
        "name": "Duplicate Check",
        "device_type": "switch",
        "ip_address": "192.0.2.42",
    }
    assert client.post("/devices", json=payload).status_code == 201
    log_output.seek(0)
    log_output.truncate(0)

    response = client.post(
        "/devices", json=payload, headers={"X-Request-ID": "duplicate-409"}
    )

    assert response.status_code == 409
    assert response.json() == {"detail": f"Device {device_id} already exists"}
    assert response.headers["X-Request-ID"] == "duplicate-409"
    warnings = [
        event
        for event in json_events(log_output.getvalue())
        if event.get("level") == "warning"
    ]
    assert len(warnings) == 1
    assert warnings[0]["error_type"] == "DeviceAlreadyExistsError"
    assert warnings[0]["device_id"] == str(device_id)
    assert warnings[0]["request_id"] == "duplicate-409"


def test_unexpected_error_logs_safe_trace_and_returns_request_id(client, log_output) -> None:
    def fail_request():
        raise RuntimeError("DEMO-DO-NOT-LOG")

    app.add_api_route(
        "/internal-error-test",
        fail_request,
        methods=["GET"],
        include_in_schema=False,
    )
    route = app.routes[-1]
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            response = test_client.get(
                "/internal-error-test",
                headers={"X-Request-ID": "unexpected-500"},
            )
    finally:
        app.routes.remove(route)

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "unexpected-500"
    assert response.text == "Internal Server Error"
    output = log_output.getvalue()
    assert "DEMO-DO-NOT-LOG" not in output
    events = json_events(output)
    failure = next(
        event for event in events if event.get("event") == "request_failed"
    )
    assert failure["error_type"]
    assert failure["request_id"] == "unexpected-500"
    assert failure["stack_trace"]
    completion = next(
        event for event in events if event.get("event") == "request_completed"
    )
    assert completion["status_code"] == 500


def test_sensitive_fields_are_redacted_in_json_logs(log_output) -> None:
    logger = structlog.get_logger("netpulse")
    logger.info(
        "redaction_demo",
        token="DEMO-DO-NOT-USE",
        device_id="RTR-TEST",
    )

    output = log_output.getvalue()
    assert "DEMO-DO-NOT-USE" not in output
    records = json_events(output)
    record = next(event for event in records if event.get("event") == "redaction_demo")
    assert record["token"] == "***"
    assert record["device_id"] == "RTR-TEST"


def test_device_analytics_endpoint_returns_repeated_alerts_and_request_id(client) -> None:
    device_id = UUID("7b9389e2-7f2e-4331-89b1-02387846e7a1")
    payload = {
        "device_id": str(device_id),
        "name": "Analytics Router",
        "device_type": "router",
        "ip_address": "192.0.2.180",
        "status": "online",
    }
    assert client.post("/devices", json=payload).status_code == 201
    assert client.patch(
        f"/devices/{device_id}/status", json={"status": "offline"}
    ).status_code == 200
    assert client.patch(
        f"/devices/{device_id}/status", json={"status": "online"}
    ).status_code == 200
    assert client.patch(
        f"/devices/{device_id}/status", json={"status": "offline"}
    ).status_code == 200

    response = client.get(
        "/analytics/devices", headers={"X-Request-ID": "analytics-check"}
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-check"
    analytics = response.json()
    assert analytics["total_devices"] == 1
    assert analytics["offline_count"] == 1
    assert analytics["total_alerts"] == 2
    assert analytics["repeated_alert_devices"] == [
        {
            "device_id": str(device_id),
            "device_name": "Analytics Router",
            "alert_count": 2,
        }
    ]
    assert len(analytics["latest_alerts"]) == 1
    assert analytics["latest_alerts"][0]["device_name"] == "Analytics Router"