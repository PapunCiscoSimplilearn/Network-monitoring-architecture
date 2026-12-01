import ipaddress
from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DeviceCreate(BaseModel):
    device_id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1, max_length=120)
    device_type: Literal["router", "switch", "server"]
    ip_address: IPv4Address
    status: Literal["online", "offline"] = "online"

    @field_validator("ip_address", mode="before")
    @classmethod
    def validate_ipv4(cls, value: object) -> IPv4Address:
        try:
            address = ipaddress.ip_address(value)
        except ValueError as exc:
            raise ValueError("ip_address must be a valid IPv4 address") from exc
        if not isinstance(address, IPv4Address):
            raise ValueError("ip_address must be a valid IPv4 address")
        return address


class DeviceResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    device_id: UUID
    name: str
    device_type: Literal["router", "switch", "server"]
    ip_address: IPv4Address
    status: Literal["online", "offline"] = "online"


class StatusUpdate(BaseModel):
    status: Literal["online", "offline"]


class AlertResponse(BaseModel):
    device_id: UUID
    message: str
    timestamp: datetime