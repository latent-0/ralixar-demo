from sqlalchemy.orm import Session
from uuid import UUID
from app.models.node_master import NodeMaster


def create(db: Session, data: dict) -> NodeMaster:
    obj = NodeMaster(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, node_id: UUID) -> NodeMaster | None:
    return db.query(NodeMaster).filter(NodeMaster.node_id == node_id).first()


def get_by_code_visible(db: Session, organization_id: UUID, node_code: str) -> NodeMaster | None:
    return (
        db.query(NodeMaster)
        .filter(
            NodeMaster.node_code == node_code,
            (NodeMaster.organization_id == organization_id) | (NodeMaster.organization_id.is_(None)),
        )
        .first()
    )


def list_visible(db: Session, organization_id: UUID, node_type: str | None = None, skip: int = 0, limit: int = 100) -> list[NodeMaster]:
    q = db.query(NodeMaster).filter(
        (NodeMaster.organization_id == organization_id) | (NodeMaster.organization_id.is_(None))
    )
    if node_type:
        q = q.filter(NodeMaster.node_type == node_type)
    return q.offset(skip).limit(limit).all()


def update(db: Session, obj: NodeMaster, data: dict) -> NodeMaster:
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj
