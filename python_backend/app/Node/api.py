from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.Node import service
from app.Node.schemas import NodeCreate, NodeUpdate, NodeResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_node(body: NodeCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body, tenant_id=current_user.tenant_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Node created successfully", data=NodeResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_nodes(node_type: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_visible(db, organization_id=current_user.organization_id, node_type=node_type, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Nodes fetched successfully", data=[NodeResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{node_id}", response_model=StandardResponse)
def get_node(node_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, node_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Node fetched successfully", data=NodeResponse.model_validate(obj).model_dump())


@router.put("/{node_id}", response_model=StandardResponse)
def update_node(node_id: UUID, body: NodeUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, node_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Node updated successfully", data=NodeResponse.model_validate(obj).model_dump())
