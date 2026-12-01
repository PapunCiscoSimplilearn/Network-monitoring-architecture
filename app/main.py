from fastapi import FastAPI

from app.routes.devices import router as devices_router

app = FastAPI(title="Network Monitoring API")
app.include_router(devices_router, prefix="/api")


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}