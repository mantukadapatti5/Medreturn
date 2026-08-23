from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float
from sqlalchemy.sql import func

from ..database import Base


class User(Base):
    """
    Single users table for all 5 roles: citizen, agent, sorter, ngo, admin.
    Role-specific extra fields (address, current_lat, ngo_type) are nullable
    so one table works for everyone - simpler than 5 separate tables.
    """
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String, nullable=False)
    email         = Column(String, unique=True, index=True, nullable=False)
    phone         = Column(String, nullable=True)
    password      = Column(String, nullable=False)
    role          = Column(String, nullable=False)  # citizen | agent | sorter | ngo | admin
    verified      = Column(Boolean, default=True)

    # Citizen-specific
    address       = Column(String, nullable=True)
    pincode       = Column(String, nullable=True)

    # Agent-specific (live GPS location)
    current_lat   = Column(Float, nullable=True)
    current_lng   = Column(Float, nullable=True)
    active        = Column(Boolean, default=True)

    # NGO-specific
    ngo_type      = Column(String, nullable=True)  # hospital | clinic | ngo

    created_at    = Column(DateTime(timezone=True), server_default=func.now())
