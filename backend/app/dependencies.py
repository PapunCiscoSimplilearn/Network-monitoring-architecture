from typing import Annotated

from fastapi import Depends

from app.db.database import SessionDependency
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def get_device_service(session: SessionDependency) -> DeviceService:
	repository = SQLAlchemyDeviceRepository(session)
	return DeviceService(repository)


DeviceServiceDependency = Annotated[
	DeviceService,
	Depends(get_device_service),
]