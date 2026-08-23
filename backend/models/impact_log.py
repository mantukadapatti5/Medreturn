from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from ..database import Base


class ImpactLog(Base):
    """
    M8 — Application event log used by the Impact Dashboard.

    This table records meaningful medicine lifecycle events.

    Main workflow:

        collected
            ↓
        sorted_valid / sorted_expired
            ↓
        NGO requested
            ↓
        awaiting_reverification
            ↓
        reverified_valid
            ↓
        returned_to_inventory
            ↓
        redistributed

    Failed re-verification:

        awaiting_reverification
            ↓
        reverified_expired / reverified_damaged
            ↓
        disposed

    Existing event types remain supported so older dashboard
    functionality is not broken.
    """

    __tablename__ = "impact_log"

    # --------------------------------------------------------
    # Primary Key
    # --------------------------------------------------------

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    # --------------------------------------------------------
    # Event Type
    # --------------------------------------------------------

    event_type = Column(
        String,
        nullable=False,
    )

    """
    Supported application event types:

    COLLECTION
        collected

    INITIAL SORTING
        sorted_valid
        sorted_expired

    NGO REDISTRIBUTION REQUEST
        ngo_requested

    SORTER RE-VERIFICATION
        awaiting_reverification
        reverified_valid
        reverified_expired
        reverified_damaged
        reverified_anomaly

    INVENTORY
        returned_to_inventory

    FINAL DISPOSITION
        redistributed
        disposed
    """

    # --------------------------------------------------------
    # Medicine Information
    # --------------------------------------------------------

    medicine_name = Column(
        String,
        nullable=True,
    )

    quantity = Column(
        Integer,
        default=0,
    )

    weight_grams = Column(
        Float,
        default=0.0,
    )

    # --------------------------------------------------------
    # Beneficiary
    # --------------------------------------------------------

    beneficiary_type = Column(
        String,
        nullable=True,
    )

    """
    Examples:

        ngo
        hospital
        clinic
        citizen
        warehouse
        disposal_facility
        None
    """

    # --------------------------------------------------------
    # Timestamp
    # --------------------------------------------------------

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )