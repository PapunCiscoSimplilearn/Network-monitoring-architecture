import asyncio

from app.services.probe import simulate_device_probe


def test_simulate_device_probe_returns_fixed_success_result() -> None:
    result = asyncio.run(simulate_device_probe("device-123"))

    assert result == {
        "device_id": "device-123",
        "reachable": True,
        "simulated": True,
    }