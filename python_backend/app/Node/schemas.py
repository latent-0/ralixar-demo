from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal
from uuid import UUID


class NodeCreate(BaseModel):
    node_type: str
    node_code: str
    node_name: str
    un_locode: Optional[str] = None
    customs_house_code: Optional[str] = None
    terminal_berth_identifier: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    geofence_geojson: Optional[str] = None
    behavior_config: Optional[dict[str, Any]] = None
    is_global: bool = False


class NodeUpdate(BaseModel):
    node_name: Optional[str] = None
    un_locode: Optional[str] = None
    customs_house_code: Optional[str] = None
    terminal_berth_identifier: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    geofence_geojson: Optional[str] = None
    behavior_config: Optional[dict[str, Any]] = None
    status: Optional[str] = None


class NodeResponse(BaseModel):
    node_id: UUID
    tenant_id: Optional[UUID] = None
    organization_id: Optional[UUID] = None
    node_type: str
    node_code: str
    node_name: str
    un_locode: Optional[str] = None
    customs_house_code: Optional[str] = None
    terminal_berth_identifier: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    geofence_geojson: Optional[str] = None
    behavior_config: Optional[dict[str, Any]] = None
    source: str
    merged_into_node_id: Optional[UUID] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
