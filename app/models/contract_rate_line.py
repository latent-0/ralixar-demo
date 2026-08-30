import uuid
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, Numeric, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class ContractRateLine(Base):
    __tablename__ = "contract_rate_line"

    rate_line_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contract_id = Column(UUID(as_uuid=True), ForeignKey("contract.contract_id", ondelete="CASCADE"), nullable=False, index=True)

    origin_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id"), nullable=True, index=True)
    destination_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id"), nullable=True, index=True)
    commodity_category_id = Column(UUID(as_uuid=True), ForeignKey("category_master.category_id", ondelete="SET NULL"), nullable=True)
    equipment_type = Column(String(20))

    rate_basis = Column(String(30), nullable=False)
    rate_amount = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    contract = relationship("Contract", back_populates="rate_lines")
