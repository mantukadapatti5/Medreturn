import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.medicine_batch import MedicineBatch
from ..models.user import User
from ..services.security import require_role


router = APIRouter(
    prefix="/redistribution",
    tags=["Redistribution"],
)


# ============================================================
# STATUS CONSTANTS
# ============================================================

STATUS_IN_STOCK = "IN_STOCK"
STATUS_REQUESTED = "REQUESTED"
STATUS_REVERIFICATION_PENDING = "REVERIFICATION_PENDING"
STATUS_READY_FOR_HANDOVER = "READY_FOR_HANDOVER"
STATUS_REDISTRIBUTED = "REDISTRIBUTED"
STATUS_DISPOSAL = "DISPOSAL"
STATUS_DISPOSED = "DISPOSED"


# ============================================================
# REQUEST SCHEMA
# ============================================================

class RequestPayload(BaseModel):
    batch_id: int = Field(..., gt=0)


# ============================================================
# HELPERS
# ============================================================

def _serialize_batch(batch: MedicineBatch) -> dict:
    return {
        "batch_id": batch.id,
        "medicine_name": batch.medicine_name,
        "quantity": batch.quantity,
        "ngo_id": batch.ngo_id,
        "classification": batch.classification,
        "confidence_score": batch.confidence_score,
        "status": batch.status,

        "sorted_at": (
            batch.sorted_at.isoformat()
            if batch.sorted_at
            else None
        ),

        "original_expiry_date": (
            batch.original_expiry_date.isoformat()
            if batch.original_expiry_date
            else None
        ),

        "verified_expiry_date": (
            batch.verified_expiry_date.isoformat()
            if batch.verified_expiry_date
            else None
        ),

        "verified_storage_condition": (
            batch.verified_storage_condition
            if batch.verified_storage_condition
            else None
        ),

        "inventory_label": (
            batch.inventory_label
            if batch.inventory_label
            else None
        ),

        "requested_at": (
            batch.redistribution_requested_at.isoformat()
            if batch.redistribution_requested_at
            else None
        ),

        "reinspection_requested_at": (
            batch.reinspection_requested_at.isoformat()
            if batch.reinspection_requested_at
            else None
        ),

        "reverification_count": (
            batch.reverification_count or 0
        ),

        "reverification_result": (
            batch.reverification_result
        ),

        "reverified_at": (
            batch.reverified_at.isoformat()
            if batch.reverified_at
            else None
        ),

        "redistributed_at": (
            batch.redistributed_at.isoformat()
            if batch.redistributed_at
            else None
        ),
    }


def _audit(
    db: Session,
    *,
    action: str,
    batch_id: int,
    actor_role: str,
    transaction_id: str | None = None,
):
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
                :action,
                'batch',
                :entity_id,
                :transaction_id,
                :actor_role,
                :created_at
            )
            """
        ),
        {
            "action": action,
            "entity_id": str(batch_id),
            "transaction_id": transaction_id,
            "actor_role": actor_role,
            "created_at": datetime.utcnow(),
        },
    )


# ============================================================
# 1. AVAILABLE INVENTORY
# ============================================================

@router.get("/available")
def available_medicines(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "ngo",
            "admin",
            "citizen",
            "agent",
            "sorter",
        )
    ),
):
    """
    Return only valid medicine batches currently available
    for NGO redistribution.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.classification == "valid",
            MedicineBatch.status == STATUS_IN_STOCK,
        )
        .order_by(
            MedicineBatch.sorted_at.desc()
        )
        .all()
    )

    items = [
        _serialize_batch(batch)
        for batch in rows
    ]

    return {
        "success": True,
        "count": len(items),
        "available": items,
    }


# ============================================================
# 2. NGO REQUEST
# ============================================================

@router.post("/request")
def request_batch(
    payload: RequestPayload,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role("ngo")
    ),
):
    """
    NGO requests a valid batch.

    IN_STOCK
        ↓
    REQUESTED
        ↓
    REVERIFICATION_PENDING
    """

    batch = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.id == payload.batch_id
        )
        .first()
    )

    if not batch:
        raise HTTPException(
            status_code=404,
            detail="Medicine batch not found.",
        )

    if batch.classification != "valid":
        raise HTTPException(
            status_code=400,
            detail=(
                "Only valid medicine batches "
                "can be requested."
            ),
        )

    if batch.status != STATUS_IN_STOCK:
        raise HTTPException(
            status_code=409,
            detail=(
                "Medicine cannot be requested. "
                f"Current status: {batch.status}."
            ),
        )

    now = datetime.utcnow()

    batch.ngo_id = user.id
    batch.redistribution_requested_at = now
    batch.reinspection_requested_at = now
    batch.status = STATUS_REVERIFICATION_PENDING

    try:
        _audit(
            db,
            action="REDISTRIBUTION_REQUESTED",
            batch_id=batch.id,
            actor_role=user.role,
        )

        db.commit()
        db.refresh(batch)

    except Exception as exc:
        db.rollback()

        print(
            f"Redistribution request failed: {exc}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to submit medicine request.",
        )

    return {
        "success": True,
        "batch_id": batch.id,
        "medicine_name": batch.medicine_name,
        "quantity": batch.quantity,
        "ngo_id": user.id,
        "status": batch.status,
        "reverification_required": True,
        "message": (
            f"{batch.medicine_name} requested successfully. "
            "The batch is now waiting for sorter re-verification."
        ),
    }


# ============================================================
# 3. MY NGO REQUESTS
# ============================================================

@router.get("/my-requests")
def my_redistribution_requests(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role("ngo")
    ),
):
    """
    Return redistribution requests belonging to the
    currently authenticated NGO.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.ngo_id == user.id
        )
        .order_by(
            MedicineBatch.redistribution_requested_at.desc()
        )
        .all()
    )

    requests = []

    for batch in rows:
        item = _serialize_batch(batch)

        # Frontend-friendly aliases.
        item["requested_at"] = (
            batch.redistribution_requested_at.isoformat()
            if batch.redistribution_requested_at
            else None
        )

        item["redistributed_at"] = (
            batch.redistributed_at.isoformat()
            if batch.redistributed_at
            else None
        )

        requests.append(item)

    return {
        "success": True,
        "count": len(requests),
        "requests": requests,
    }


# ============================================================
# 4. SORTER RE-VERIFICATION QUEUE
# ============================================================

@router.get("/reverification-queue")
def reverification_queue(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Requests waiting for sorter re-verification.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.status
            == STATUS_REVERIFICATION_PENDING
        )
        .order_by(
            MedicineBatch.reinspection_requested_at.asc()
        )
        .all()
    )

    requests = [
        _serialize_batch(batch)
        for batch in rows
    ]

    return {
        "success": True,
        "count": len(requests),
        "requests": requests,
    }


# ============================================================
# 5. BACKWARD COMPATIBLE REINSPECTION QUEUE
# ============================================================

@router.get("/reinspection-queue")
def reinspection_queue(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Backward-compatible alias for the sorter dashboard.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.status
            == STATUS_REVERIFICATION_PENDING
        )
        .order_by(
            MedicineBatch.reinspection_requested_at.asc()
        )
        .all()
    )

    requests = [
        _serialize_batch(batch)
        for batch in rows
    ]

    return {
        "success": True,
        "count": len(requests),
        "requests": requests,
    }


# ============================================================
# 6. START RE-VERIFICATION
# ============================================================

@router.patch("/{batch_id}/start-reverification")
def start_reverification(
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
    Marks a request as actively being processed by sorter.

    Current implementation keeps the workflow state as
    REVERIFICATION_PENDING until the actual inspection endpoint
    records PASS/FAIL.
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

    if batch.status != STATUS_REVERIFICATION_PENDING:
        raise HTTPException(
            status_code=400,
            detail=(
                "Re-verification cannot start. "
                f"Current status: {batch.status}."
            ),
        )

    return {
        "success": True,
        "batch_id": batch.id,
        "status": batch.status,
        "message": (
            f"{batch.medicine_name} is ready "
            "for physical re-verification."
        ),
    }


# ============================================================
# 7. LEGACY START-REINSPECTION ENDPOINT
# ============================================================

@router.patch("/{batch_id}/start-reinspection")
def start_reinspection(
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
    Backward-compatible alias.
    """

    return start_reverification(
        batch_id=batch_id,
        db=db,
        user=user,
    )


# ============================================================
# 8. SORTER / ADMIN REQUEST LIST
# ============================================================

@router.get("/requests")
def redistribution_requests(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):
    """
    Backward-compatible request endpoint.
    """

    rows = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.status
            == STATUS_REVERIFICATION_PENDING
        )
        .order_by(
            MedicineBatch.created_at.desc()
        )
        .all()
    )

    requests = [
        _serialize_batch(batch)
        for batch in rows
    ]

    return {
        "success": True,
        "count": len(requests),
        "requests": requests,
    }


# ============================================================
# 9. FINAL HANDOVER
# ============================================================

@router.patch("/{batch_id}/confirm-handover")
def confirm_handover(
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
    Final physical handover.

    READY_FOR_HANDOVER
        ↓
    REDISTRIBUTED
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

    if batch.status != STATUS_READY_FOR_HANDOVER:
        raise HTTPException(
            status_code=400,
            detail=(
                "Handover is not allowed yet. "
                f"Current status: {batch.status}. "
                "The batch must pass re-verification first."
            ),
        )

    if batch.ngo_id is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "No NGO is associated with this "
                "redistribution request."
            ),
        )

    now = datetime.utcnow()

    tx_id = (
        f"TX-RED-"
        f"{uuid.uuid4().hex[:12].upper()}"
    )

    batch.status = STATUS_REDISTRIBUTED
    batch.redistributed_at = now
    batch.blockchain_tx_id = tx_id

    try:

        db.execute(
            text(
                """
                INSERT INTO impact_log
                (
                    event_type,
                    medicine_name,
                    quantity,
                    beneficiary_type,
                    created_at
                )
                VALUES
                (
                    'redistributed',
                    :name,
                    :quantity,
                    'ngo',
                    :created_at
                )
                """
            ),
            {
                "name": batch.medicine_name,
                "quantity": batch.quantity,
                "created_at": now,
            },
        )

        _audit(
            db,
            action="REDISTRIBUTED",
            batch_id=batch.id,
            actor_role=user.role,
            transaction_id=tx_id,
        )

        db.commit()
        db.refresh(batch)

    except Exception as exc:

        db.rollback()

        print(
            f"Handover transaction failed: {exc}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Handover could not be completed. "
                "No redistribution was committed."
            ),
        )

    return {
        "success": True,
        "batch_id": batch.id,
        "medicine_name": batch.medicine_name,
        "quantity": batch.quantity,
        "ngo_id": batch.ngo_id,
        "status": STATUS_REDISTRIBUTED,
        "redistributed_at": now.isoformat(),
        "transaction_reference": tx_id,
        "message": (
            f"{batch.medicine_name} successfully "
            "handed over to the NGO."
        ),
    }