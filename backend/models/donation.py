from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey
from sqlalchemy.sql import func

from ..database import Base


class Donation(Base):
    """M2 — Citizen donation requests. The starting point of the whole flow."""
    __tablename__ = "donations"

    id              = Column(Integer, primary_key=True, index=True)
    citizen_id      = Column(Integer, ForeignKey("users.id"), nullable=False)
    medicine_name   = Column(String, nullable=False)
    quantity        = Column(Integer, default=1)
    expiry_date     = Column(Date, nullable=True)
    photo_url       = Column(String, nullable=True)

    status          = Column(String, default="PENDING_PICKUP")
    # PENDING_PICKUP -> ASSIGNED -> COLLECTED -> SORTED -> REDISTRIBUTED/DISPOSED

    pickup_slot     = Column(DateTime, nullable=True)
    agent_id        = Column(Integer, ForeignKey("users.id"), nullable=True)
    collected_at    = Column(DateTime, nullable=True)

    pickup_address  = Column(String, nullable=True)
    pickup_lat      = Column(Float, nullable=True)
    pickup_lng      = Column(Float, nullable=True)

    qr_code         = Column(String, unique=True, nullable=True)

    created_at      = Column(DateTime(timezone=True), server_default=func.now())
