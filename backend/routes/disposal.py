"""
Disposal Management

Workflow:

    SORTING
       |
       | classification = expired
       v
    IN_STOCK
       |
       v
    DISPOSAL QUEUE
       |
       | sorter/admin selects configured facility
       v
    DISPOSED
       |
       +--> impact_log
       |
       +--> audit_trail
       |
       +--> application transaction reference

IMPORTANT:
- This module handles ONLY expired medicine batches.
- It does NOT handle NGO redistribution.
- blockchain_tx_id is an application-generated transaction/audit
  reference unless a real blockchain network is connected.
- Disposal facilities configured here are application configuration
  values. The application itself does not verify external regulatory
  licensing.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.medicine_batch import MedicineBatch
from ..models.user import User
from ..services.security import require_role


router = APIRouter(
    prefix="/disposal",
    tags=["Disposal"],
)


# ============================================================
# CONFIGURED DISPOSAL FACILITIES
# ============================================================
#
# These are application-configured facility names.
# They should NOT be described as officially licensed unless
# that information is verified externally.
#
# Later, these can be moved into a database/configuration table.
# ============================================================

DISPOSAL_FACILITIES = [
    "GreenCycle Pharma Waste Pvt Ltd - Mysuru",
    "SafeDispose Biomedical - Bengaluru",
    "EcoPharm Disposal Unit - Mandya",
]


# Backward-compatible alias if frontend/code expects this name.
LICENSED_FACILITIES = DISPOSAL_FACILITIES


# ============================================================
# REQUEST SCHEMA
# ============================================================

class DisposeRequest(BaseModel):
    batch_id: int
    facility: str


# ============================================================
# SERIALIZATION HELPER
# ============================================================

def _batch_to_dict(batch: MedicineBatch):
    """
    Convert a MedicineBatch object into a JSON-safe dictionary.
    """

    return {
        "batch_id": batch.id,
        "donation_id": batch.donation_id,
        "medicine_name": batch.medicine_name,
        "quantity": batch.quantity,
        "classification": batch.classification,
        "confidence_score": batch.confidence_score,
        "status": batch.status,
        "sorted_by": batch.sorted_by,
        "sorted_at": (
            batch.sorted_at.isoformat()
            if batch.sorted_at
            else None
        ),
        "disposal_facility": batch.disposal_facility,
        "disposed_at": (
            batch.disposed_at.isoformat()
            if batch.disposed_at
            else None
        ),
        "transaction_reference": batch.blockchain_tx_id,
        "created_at": (
            batch.created_at.isoformat()
            if batch.created_at
            else None
        ),
    }


# ============================================================
# GET DISPOSAL QUEUE
# ============================================================

@router.get("/queue")
def disposal_queue(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Return all expired medicine batches that are waiting
    for disposal.

    Required condition:

        classification = expired
        status         = IN_STOCK

    These batches have NOT yet been disposed.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.classification == "expired",
            MedicineBatch.status == "IN_STOCK",
        )
        .order_by(
            MedicineBatch.sorted_at.asc()
        )
        .all()
    )

    queue = [
        _batch_to_dict(batch)
        for batch in rows
    ]

    return {
        "success": True,
        "count": len(queue),
        "queue": queue,
        "facilities": DISPOSAL_FACILITIES,
    }


# ============================================================
# GET SINGLE DISPOSAL BATCH
# ============================================================

@router.get("/{batch_id}")
def get_disposal_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Return detailed information about a specific disposal batch.
    """

    batch = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.id == batch_id
        )
        .first()
    )

    if not batch:
        raise HTTPException(
            status_code=404,
            detail="Medicine batch not found.",
        )

    if batch.classification != "expired":
        raise HTTPException(
            status_code=400,
            detail=(
                "This batch is not classified as expired "
                "and therefore does not belong to the disposal workflow."
            ),
        )

    return {
        "success": True,
        "batch": _batch_to_dict(batch),
        "facilities": DISPOSAL_FACILITIES,
    }


# ============================================================
# CONFIRM DISPOSAL
# ============================================================

@router.post("/confirm")
def confirm_disposal(
    req: DisposeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Confirm disposal of an expired medicine batch.

    Workflow:

        EXPIRED + IN_STOCK
                |
                v
             DISPOSED

    This operation also creates:

        1. Application transaction reference
        2. Impact log
        3. Audit trail
    """

    # ========================================================
    # 1. VALIDATE BATCH ID
    # ========================================================

    if req.batch_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid medicine batch ID.",
        )

    # ========================================================
    # 2. VALIDATE FACILITY
    # ========================================================

    if not req.facility:
        raise HTTPException(
            status_code=400,
            detail="Disposal facility is required.",
        )

    facility = req.facility.strip()

    if facility not in DISPOSAL_FACILITIES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid disposal facility. "
                "Select a facility from the configured facility list."
            ),
        )

    # ========================================================
    # 3. FIND BATCH
    # ========================================================

    batch = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.id == req.batch_id
        )
        .first()
    )

    if not batch:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Medicine batch {req.batch_id} "
                "was not found."
            ),
        )

    # ========================================================
    # 4. VALIDATE CLASSIFICATION
    # ========================================================

    if batch.classification != "expired":
        raise HTTPException(
            status_code=400,
            detail=(
                f"Batch {batch.id} has classification "
                f"'{batch.classification}'. "
                "Only expired medicine can enter the disposal workflow."
            ),
        )

    # ========================================================
    # 5. VALIDATE CURRENT STATUS
    # ========================================================

    if batch.status != "IN_STOCK":
        raise HTTPException(
            status_code=400,
            detail=(
                f"Batch {batch.id} cannot be disposed because "
                f"its current status is '{batch.status}'. "
                "Expected status: IN_STOCK."
            ),
        )

    # ========================================================
    # 6. CREATE TRANSACTION REFERENCE
    # ========================================================

    now = datetime.utcnow()

    transaction_id = (
        f"TX-DISP-{uuid.uuid4().hex[:12].upper()}"
    )

    # ========================================================
    # 7. UPDATE BATCH
    # ========================================================

    batch.status = "DISPOSED"
    batch.disposal_facility = facility
    batch.disposed_at = now
    batch.blockchain_tx_id = transaction_id

    # ========================================================
    # 8. CREATE IMPACT LOG
    # ========================================================

    try:

        db.execute(
            text(
                """
                INSERT INTO impact_log
                (
                    event_type,
                    medicine_name,
                    quantity,
                    created_at
                )
                VALUES
                (
                    'disposed',
                    :medicine_name,
                    :quantity,
                    :created_at
                )
                """
            ),
            {
                "medicine_name": batch.medicine_name,
                "quantity": batch.quantity,
                "created_at": now,
            },
        )

        # ====================================================
        # 9. CREATE AUDIT TRAIL
        # ====================================================

        db.execute(
            text(
                """
                INSERT INTO audit_trail
                (
                    action,
                    entity_type,
                    entity_id,
                    blockchain_hash,
                    actor_role,
                    created_at
                )
                VALUES
                (
                    'DISPOSED',
                    'batch',
                    :entity_id,
                    :transaction_id,
                    :actor_role,
                    :created_at
                )
                """
            ),
            {
                "entity_id": str(batch.id),
                "transaction_id": transaction_id,
                "actor_role": user.role,
                "created_at": now,
            },
        )

        # ====================================================
        # 10. COMMIT EVERYTHING TOGETHER
        # ====================================================

        db.commit()
        db.refresh(batch)

    except Exception as exc:

        db.rollback()

        print(
            f"Disposal transaction failed for batch "
            f"{req.batch_id}: {exc}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Disposal could not be completed because "
                "the database audit transaction failed. "
                "No disposal record was committed."
            ),
        )

    # ========================================================
    # 11. RESPONSE
    # ========================================================

    return {
        "success": True,
        "batch_id": batch.id,
        "medicine_name": batch.medicine_name,
        "quantity": batch.quantity,
        "classification": batch.classification,
        "status": batch.status,
        "facility": batch.disposal_facility,
        "disposed_at": (
            batch.disposed_at.isoformat()
            if batch.disposed_at
            else None
        ),
        "transaction_reference": transaction_id,
        "audit_recorded": True,
        "message": (
            f"{batch.medicine_name} batch {batch.id} "
            f"has been recorded as disposed at "
            f"{facility}."
        ),
    }


# ============================================================
# DISPOSAL HISTORY
# ============================================================

@router.get("/history/all")
def disposal_history(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Return all batches that have already been disposed.

    This allows the sorter/admin dashboard to show historical
    disposal activity separately from the active disposal queue.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.classification == "expired",
            MedicineBatch.status == "DISPOSED",
        )
        .order_by(
            MedicineBatch.disposed_at.desc()
        )
        .all()
    )

    history = [
        _batch_to_dict(batch)
        for batch in rows
    ]

    return {
        "success": True,
        "count": len(history),
        "history": history,
    }