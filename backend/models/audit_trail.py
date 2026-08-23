from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from ..database import Base


class AuditTrail(Base):
    """M7/M9 — Tamper-evident log for every disposal/redistribution event."""
    __tablename__ = "audit_trail"

    id               = Column(Integer, primary_key=True, index=True)
    action           = Column(String, nullable=False)
    entity_type      = Column(String, nullable=False)
    entity_id        = Column(String, nullable=False)
    blockchain_hash  = Column(String, nullable=True)
    actor_role       = Column(String, nullable=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
