from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.sql import func

from ..database import Base


class MedicineBatch(Base):
    """
    Medicine batch created after initial sorting.

    WORKFLOW
    --------

    Initial:

        Donation
            ↓
        COLLECTED
            ↓
        SORTER
            ↓
        Classification
            ├── valid   → IN_STOCK
            └── expired → DISPOSAL

    Redistribution:

        IN_STOCK
            ↓
        NGO REQUEST
            ↓
        REVERIFICATION_PENDING
            ↓
        SORTER RE-VERIFICATION
            ├── PASSED → READY_FOR_HANDOVER
            │                ↓
            │           REDISTRIBUTED
            │
            └── FAILED → DISPOSAL

    IMPORTANT
    ---------

    blockchain_tx_id is currently only an application-generated
    transaction/audit reference unless a real blockchain network
    is connected.
    """

    __tablename__ = "medicine_batches"

    # ============================================================
    # PRIMARY IDENTIFICATION
    # ============================================================

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    donation_id = Column(
        Integer,
        ForeignKey("donations.id"),
        nullable=True,
        index=True,
    )

    medicine_name = Column(
        String,
        nullable=False,
    )

    quantity = Column(
        Integer,
        default=1,
        nullable=False,
    )

    # ============================================================
    # INITIAL CLASSIFICATION
    # ============================================================

    classification = Column(
        String,
        default="pending",
        nullable=False,
        index=True,
    )

    # pending
    # valid
    # expired

    confidence_score = Column(
        Float,
        default=0.0,
        nullable=False,
    )

    sorted_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
    )

    sorted_at = Column(
        DateTime,
        nullable=True,
    )

    # ============================================================
    # ORIGINAL MEDICINE INFORMATION
    # ============================================================

    # Original manufacturer's / donation expiry date.
    #
    # This value must NEVER be overwritten during re-verification.

    original_expiry_date = Column(
        DateTime,
        nullable=True,
    )

    # ============================================================
    # WORKFLOW STATUS
    # ============================================================

    status = Column(
        String,
        default="IN_STOCK",
        nullable=False,
        index=True,
    )

    # Valid states:
    #
    # IN_STOCK
    # REQUESTED
    # REVERIFICATION_PENDING
    # READY_FOR_HANDOVER
    # REDISTRIBUTED
    # DISPOSAL
    # DISPOSED

    # ============================================================
    # NGO REDISTRIBUTION
    # ============================================================

    ngo_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    redistribution_requested_at = Column(
        DateTime,
        nullable=True,
    )

    # Explicit timestamp for sorter re-verification queue.
    reinspection_requested_at = Column(
        DateTime,
        nullable=True,
        index=True,
    )

    redistributed_at = Column(
        DateTime,
        nullable=True,
    )

    # ============================================================
    # RE-VERIFICATION
    # ============================================================

    reverification_count = Column(
        Integer,
        default=0,
        nullable=False,
    )

    reverification_result = Column(
        String,
        nullable=True,
    )

    # PASSED
    # FAILED

    reverified_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
    )

    reverified_at = Column(
        DateTime,
        nullable=True,
    )

    # ============================================================
    # RE-VERIFICATION CHECKS
    # ============================================================

    packaging_intact = Column(
        Boolean,
        nullable=True,
    )

    storage_temp_c = Column(
        Float,
        nullable=True,
    )

    anomaly_detected = Column(
        Boolean,
        nullable=True,
    )

    physical_condition = Column(
        String,
        nullable=True,
    )

    label_condition = Column(
        String,
        nullable=True,
    )

    reverification_notes = Column(
        String,
        nullable=True,
    )

    # ============================================================
    # VERIFICATION / TRACEABILITY
    # ============================================================

    verification_id = Column(
        String,
        nullable=True,
        index=True,
    )

    label_version = Column(
        Integer,
        default=1,
        nullable=False,
    )

    verification_date = Column(
        DateTime,
        nullable=True,
    )

    # ============================================================
    # VERIFIED INFORMATION
    # ============================================================

    # These are verification observations.
    # They do NOT replace original_expiry_date.

    verified_expiry_date = Column(
        DateTime,
        nullable=True,
    )

    verified_storage_condition = Column(
        String,
        nullable=True,
    )

    inventory_label = Column(
        String,
        nullable=True,
    )

    # ============================================================
    # DISPOSAL
    # ============================================================

    disposal_facility = Column(
        String,
        nullable=True,
    )

    disposed_at = Column(
        DateTime,
        nullable=True,
    )

    # ============================================================
    # AUDIT / TRANSACTION
    # ============================================================

    blockchain_tx_id = Column(
        String,
        nullable=True,
    )

    # ============================================================
    # CREATION
    # ============================================================

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )