import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from datetime import datetime

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.shipment import Shipment
from app.models.declaration import Declaration
from app.models.declaration_item import DeclarationItem
from app.models.item_master import ItemMaster
from app.models.item_hs_code_history import ItemHsCodeHistory
from app.declarations.schemas import ShipmentCreate, ShipmentResponse, DeclarationResponse, DeclarationItemResponse
from app.auth.schemas import StandardResponse
from app.services.kafka_events import kafka_service

router = APIRouter()

@router.post("/me/shipments", response_model=StandardResponse)
def create_shipment(
    shipment_in: ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=403, detail="User not part of a tenant")
        
    db_shipment = Shipment(
        tenant_id=current_user.tenant_id,
        shipment_reference=shipment_in.shipment_reference,
        direction=shipment_in.direction,
        mode=shipment_in.mode,
        port_of_loading=shipment_in.port_of_loading,
        port_of_discharge=shipment_in.port_of_discharge
    )
    db.add(db_shipment)
    db.commit()
    db.refresh(db_shipment)
    
    return StandardResponse(success=True, message="Shipment created", data=ShipmentResponse.model_validate(db_shipment))

@router.get("/me/shipments", response_model=StandardResponse)
def get_shipments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=403, detail="User not part of a tenant")
        
    shipments = db.query(Shipment).filter(Shipment.tenant_id == current_user.tenant_id).order_by(Shipment.created_at.desc()).all()
    
    data = [ShipmentResponse.model_validate(s).model_dump() for s in shipments]
    return StandardResponse(success=True, message="Shipments fetched", data=data)

@router.post("/me/shipments/{shipment_id}/declarations/build", response_model=StandardResponse)
async def build_declaration(
    shipment_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Deterministically builds a Declaration (BoE or SB) from the canonical shipment.
    Populates field lineage for every field.
    """
    if not current_user.tenant_id:
        raise HTTPException(status_code=403, detail="User not part of a tenant")
        
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id, Shipment.tenant_id == current_user.tenant_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    # In a real environment, this would pull extracted document data and master data
    # For MVP, we simulate assembling the declaration deterministically.
    
    decl_type = "BOE" if shipment.direction == "IMPORT" else "SB"
    
    header_data = {
        "port_code": shipment.port_of_discharge if shipment.direction == "IMPORT" else shipment.port_of_loading,
        "importer_exporter_code": "0123456789", # Mocked
        "ad_code": "1234567" # Mocked
    }
    
    field_lineage = {
        "port_code": {
            "source_type": "shipment_canonical",
            "reference_id": str(shipment.id),
            "timestamp": datetime.utcnow().isoformat()
        },
        "importer_exporter_code": {
            "source_type": "party_master",
            "reference_id": "tenant_default",
            "timestamp": datetime.utcnow().isoformat()
        },
        "ad_code": {
            "source_type": "party_master",
            "reference_id": "tenant_default",
            "timestamp": datetime.utcnow().isoformat()
        }
    }
    
    declaration = Declaration(
        tenant_id=current_user.tenant_id,
        shipment_id=shipment.id,
        declaration_type=decl_type,
        variant="NORMAL",
        status="DRAFT",
        header_data=header_data,
        field_lineage=field_lineage
    )
    db.add(declaration)
    db.commit()
    db.refresh(declaration)

    # Attach all items for this tenant to the declaration as a mock (for MVP)
    items = db.query(ItemMaster).filter(ItemMaster.tenant_id == current_user.tenant_id).all()
    
    seq = 1
    for item in items:
        # We assume the price is mocked to 100 if we didn't store it
        qty = 10 if seq == 1 else 50
        price = 100.00
        
        # We need the HSN code from history
        hsn_hist = db.query(ItemHsCodeHistory).filter(ItemHsCodeHistory.item_id == item.item_id).first()
        hsn_code = hsn_hist.hs_code if hsn_hist else "000000"

        decl_item = DeclarationItem(
            declaration_id=declaration.id,
            sequence_number=seq,
            item_master_id=item.item_id,
            hs_code=hsn_code,
            description=item.item_name,
            quantity=qty,
            uqc=item.uqc or "NOS",
            unit_price=price,
            assessable_value=qty * price
        )
        db.add(decl_item)
        seq += 1

    db.commit()
    
    # EMIT USAGE EVENT (E0-S4 Requirement)
    await kafka_service.emit_event(
        topic="usage.events",
        event_type="declaration_built",
        tenant_id=str(current_user.tenant_id),
        payload={"declaration_id": str(declaration.id), "type": decl_type},
        correlation_id=str(shipment.id)
    )

    # Fetch the items we just created to include them in the response
    created_items = db.query(DeclarationItem).filter(DeclarationItem.declaration_id == declaration.id).all()
    items_data = [DeclarationItemResponse.model_validate(i).model_dump() for i in created_items]

    return StandardResponse(success=True, message=f"{decl_type} Assembled", data={
        "id": declaration.id,
        "declaration_type": declaration.declaration_type,
        "header_data": declaration.header_data,
        "field_lineage": declaration.field_lineage,
        "items": items_data
    })

@router.get("/me/declarations/{declaration_id}", response_model=StandardResponse)
def get_declaration(
    declaration_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=403, detail="User not part of a tenant")
        
    declaration = db.query(Declaration).filter(Declaration.id == declaration_id, Declaration.tenant_id == current_user.tenant_id).first()
    if not declaration:
        raise HTTPException(status_code=404, detail="Declaration not found")
        
    items = db.query(DeclarationItem).filter(DeclarationItem.declaration_id == declaration.id).all()
    
    resp_data = DeclarationResponse.model_validate(declaration).model_dump()
    resp_data["items"] = [DeclarationItemResponse.model_validate(i).model_dump() for i in items]
    
    return StandardResponse(success=True, message="Declaration fetched", data=resp_data)
