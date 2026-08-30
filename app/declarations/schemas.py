from pydantic import BaseModel, UUID4, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ShipmentCreate(BaseModel):
    shipment_reference: str
    direction: str = Field(..., description="IMPORT or EXPORT")
    mode: str = Field(..., description="OCEAN, AIR, ROAD, RAIL")
    port_of_loading: Optional[str] = None
    port_of_discharge: Optional[str] = None

class ShipmentResponse(ShipmentCreate):
    id: UUID4
    tenant_id: UUID4
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class DeclarationItemResponse(BaseModel):
    id: UUID4
    sequence_number: int
    hs_code: str
    description: str
    quantity: float
    uqc: str
    unit_price: Optional[float]
    assessable_value: float

    class Config:
        from_attributes = True

class DeclarationResponse(BaseModel):
    id: UUID4
    tenant_id: UUID4
    shipment_id: UUID4
    declaration_type: str
    variant: str
    status: str
    version: int
    header_data: Dict[str, Any]
    field_lineage: Dict[str, Any]
    items: List[DeclarationItemResponse] = []
    
    class Config:
        from_attributes = True
