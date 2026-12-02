from fastapi.routing import APIRoute

from app.routes.devices import router


def test_device_summary_route_precedes_device_id_route() -> None:
    device_routes = [
        route.path
        for route in router.routes
        if isinstance(route, APIRoute)
    ]

    assert device_routes.index("/devices/summary") < device_routes.index(
        "/devices/{device_id}"
    )
    assert "/devices/{device_id}/probe" in device_routes