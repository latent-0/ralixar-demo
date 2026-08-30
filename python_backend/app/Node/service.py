from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Node import repository as repo
from app.Node.schemas import NodeCreate, NodeUpdate
from app.models.node_master import NodeMaster

_VALID_NODE_TYPES = {"PORT", "ICD", "CFS", "AIRPORT", "PLANT", "WAREHOUSE"}


def create(db: Session, node_in: NodeCreate, tenant_id: UUID, organization_id: UUID) -> NodeMaster:
    if node_in.node_type not in _VALID_NODE_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"node_type must be one of {sorted(_VALID_NODE_TYPES)}.")
    if repo.get_by_code_visible(db, organization_id, node_in.node_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A visible node with this code already exists.")
    data = node_in.model_dump(exclude={"is_global"})
    if node_in.is_global:
        data.update({"tenant_id": None, "organization_id": None, "source": "GLOBAL_SEED"})
    else:
        data.update({"tenant_id": tenant_id, "organization_id": organization_id, "source": "TENANT_ENTRY"})
    data["status"] = "ACTIVE"
    return repo.create(db, data)


def get(db: Session, node_id: UUID, organization_id: UUID) -> NodeMaster:
    obj = repo.get(db, node_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Node not found")
    if obj.organization_id is not None and obj.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this node")
    return obj


def list_visible(db: Session, organization_id: UUID, node_type: str | None = None, skip: int = 0, limit: int = 100) -> list[NodeMaster]:
    return repo.list_visible(db, organization_id, node_type, skip, limit)


def update(db: Session, node_id: UUID, node_in: NodeUpdate, organization_id: UUID) -> NodeMaster:
    obj = get(db, node_id, organization_id)
    if obj.organization_id is None:
        raise HTTPException(status_code=403, detail="Global nodes cannot be edited by tenants.")
    return repo.update(db, obj, node_in.model_dump(exclude_unset=True))
