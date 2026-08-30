import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class NodeMaster(Base):
    """
    Ports/ICDs/CFSs/airports/plants/warehouses. Global rows have
    organization_id NULL. Soft merge via merged_into_node_id (the
    separate node_dedup_candidate table is dropped - dedup routes
    through the generic dedup_candidate with master_type=NODE_MASTER).
    """
    __tablename__ = "node_master"

    node_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=True, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=True, index=True)

    node_type = Column(String(20), nullable=False, index=True)
    node_code = Column(String(50), nullable=False, index=True)
    node_name = Column(String(255), nullable=False)
    un_locode = Column(String(10), index=True)
    customs_house_code = Column(String(20))
    terminal_berth_identifier = Column(String(100))
    address = Column(Text)
    latitude = Column(Numeric(9, 6))
    longitude = Column(Numeric(9, 6))
    geofence_geojson = Column(Text)
    behavior_config = Column(JSONB)

    source = Column(String(20), nullable=False, default="TENANT_ENTRY")
    merged_into_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="SET NULL"), nullable=True)
    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
