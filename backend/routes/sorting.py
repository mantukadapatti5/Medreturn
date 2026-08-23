from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.donation import Donation
from ..models.medicine_batch import MedicineBatch
from ..models.user import User
from ..services.security import require_role
from ..ml.expiry_classifier import classify_medicine


router = APIRouter(
    prefix="/sorting",
    tags=["Sorting"],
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
# DEMO QUEUE
# ============================================================

DEMO_QUEUE = [
    {
        "donation_id": 9001,
        "medicine_name": "Amoxicillin 250mg",
        "quantity": 12,
        "expiry_date": "2025-03-15",
        "collected_at": str(datetime.utcnow()),
        "photo_url": None,
    },
    {
        "donation_id": 9002,
        "medicine_name": "Paracetamol 500mg",
        "quantity": 30,
        "expiry_date": "2027-08-20",
        "collected_at": str(datetime.utcnow()),
        "photo_url": None,
    },
]


# ============================================================
# DATE PARSER
# ============================================================

def _parse_date(value) -> Optional[date]:

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):

        cleaned = value.strip()

        formats = (
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%Y/%m/%d",
            "%d-%m-%Y",
        )

        for fmt in formats:

            try:
                return datetime.strptime(
                    cleaned[:10],
                    fmt,
                ).date()

            except ValueError:
                continue

    return None


# ============================================================
# REQUEST SCHEMAS
# ============================================================

class SortRequest(BaseModel):

    donation_id: int = Field(..., gt=0)

    packaging_intact: bool = True

    storage_temp_c: float = Field(
        default=25.0,
        ge=-50,
        le=100,
    )


class ReinspectionRequest(BaseModel):

    batch_id: int = Field(..., gt=0)

    packaging_intact: bool = True

    storage_temp_c: float = Field(
        default=25.0,
        ge=-50,
        le=100,
    )

    anomaly_detected: bool = False

    physical_condition: str = Field(
        default="GOOD",
        min_length=1,
        max_length=50,
    )

    label_condition: str = Field(
        default="INTACT",
        min_length=1,
        max_length=50,
    )

    inspection_notes: Optional[str] = Field(
        default=None,
        max_length=1000,
    )


# ============================================================
# GET EXPIRY DATE
# ============================================================

def _get_batch_expiry_date(
    batch: MedicineBatch,
    db: Session,
) -> Optional[date]:

    if batch.original_expiry_date:
        return batch.original_expiry_date.date()

    if not batch.donation_id:
        return None

    donation = (
        db.query(Donation)
        .filter(
            Donation.id == batch.donation_id
        )
        .first()
    )

    if not donation:
        return None

    return _parse_date(
        donation.expiry_date
    )


# ============================================================
# CLASSIFIER
# ============================================================

def _classify(
    expiry_date: Optional[date],
    packaging_intact: bool,
    storage_temp_c: float,
):
    return classify_medicine(
        expiry_date=expiry_date,
        packaging_intact=packaging_intact,
        storage_temp_c=storage_temp_c,
    )


# ============================================================
# INITIAL SORTING QUEUE
# ============================================================

@router.get("/queue")
def sorting_queue(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):

    try:

        rows = (
            db.query(Donation)
            .filter(
                Donation.status == "COLLECTED"
            )
            .order_by(
                Donation.collected_at.asc()
            )
            .all()
        )

        queue = [
            {
                "donation_id": donation.id,
                "medicine_name": donation.medicine_name,
                "quantity": donation.quantity,
                "expiry_date": (
                    str(donation.expiry_date)
                    if donation.expiry_date
                    else None
                ),
                "collected_at": (
                    str(donation.collected_at)
                    if donation.collected_at
                    else None
                ),
                "photo_url": donation.photo_url,
            }
            for donation in rows
        ]

    except Exception as exc:

        print(
            f"Sorting queue database error: {exc}"
        )

        queue = []

    if not queue:
        queue = DEMO_QUEUE

    return {
        "success": True,
        "count": len(queue),
        "queue": queue,
    }


# ============================================================
# INITIAL CLASSIFICATION
# ============================================================

@router.post("/classify")
def classify_and_create_batch(
    req: SortRequest,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):

    is_demo = req.donation_id >= 9000

    # --------------------------------------------------------
    # GET DONATION
    # --------------------------------------------------------

    if is_demo:

        demo = next(
            (
                item
                for item in DEMO_QUEUE
                if item["donation_id"] == req.donation_id
            ),
            None,
        )

        if not demo:
            raise HTTPException(
                status_code=404,
                detail="Demo donation not found.",
            )

        medicine_name = demo["medicine_name"]
        quantity = demo["quantity"]

        expiry_date = _parse_date(
            demo["expiry_date"]
        )

        safe_donation_id = None

    else:

        donation = (
            db.query(Donation)
            .filter(
                Donation.id == req.donation_id
            )
            .first()
        )

        if not donation:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Donation {req.donation_id} "
                    "not found."
                ),
            )

        if donation.status != "COLLECTED":
            raise HTTPException(
                status_code=400,
                detail=(
                    "This donation is not waiting "
                    "for sorting."
                ),
            )

        medicine_name = donation.medicine_name
        quantity = donation.quantity

        expiry_date = _parse_date(
            donation.expiry_date
        )

        safe_donation_id = donation.id

    # --------------------------------------------------------
    # CLASSIFY
    # --------------------------------------------------------

    result = _classify(
        expiry_date=expiry_date,
        packaging_intact=req.packaging_intact,
        storage_temp_c=req.storage_temp_c,
    )

    classification = result["classification"]

    # --------------------------------------------------------
    # DETERMINE STATUS
    # --------------------------------------------------------

    if classification == "valid":
        status = STATUS_IN_STOCK
    else:
        # Expired/invalid batches also land IN_STOCK — the disposal
        # queue (routes/disposal.py) filters on classification=="expired"
        # AND status=="IN_STOCK". Using STATUS_DISPOSAL here made expired
        # batches permanently invisible to the disposal queue.
        status = STATUS_IN_STOCK

    # --------------------------------------------------------
    # CREATE BATCH
    # --------------------------------------------------------

    batch = MedicineBatch(
        donation_id=safe_donation_id,
        medicine_name=medicine_name,
        quantity=quantity,
        classification=classification,
        confidence_score=result["confidence_score"],
        sorted_by=user.id,
        sorted_at=datetime.utcnow(),
        status=status,

        original_expiry_date=(
            datetime.combine(
                expiry_date,
                datetime.min.time(),
            )
            if expiry_date
            else None
        ),

        packaging_intact=req.packaging_intact,
        storage_temp_c=req.storage_temp_c,

        verification_date=datetime.utcnow(),
        verified_expiry_date=(
            datetime.combine(
                expiry_date,
                datetime.min.time(),
            )
            if expiry_date
            else None
        ),

        label_version=1,
    )

    db.add(batch)

    if not is_demo and safe_donation_id:
        donation.status = "SORTED"

    try:

        db.commit()
        db.refresh(batch)

    except Exception as exc:

        db.rollback()

        print(
            f"Batch creation failed: {exc}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to create medicine batch.",
        )

    # --------------------------------------------------------
    # IMPACT LOG
    # --------------------------------------------------------

    try:

        event_type = (
            "sorted_valid"
            if classification == "valid"
            else "sorted_expired"
        )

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
                    :event_type,
                    :medicine_name,
                    :quantity,
                    :created_at
                )
                """
            ),
            {
                "event_type": event_type,
                "medicine_name": medicine_name,
                "quantity": quantity,
                "created_at": datetime.utcnow(),
            },
        )

        db.commit()

    except Exception as exc:

        print(
            f"Impact logging failed: {exc}"
        )

        db.rollback()

    return {
        "success": True,
        "batch_id": batch.id,
        "medicine_name": medicine_name,
        "quantity": quantity,

        "expiry_date": (
            expiry_date.isoformat()
            if expiry_date
            else None
        ),

        "days_remaining": result.get(
            "days_remaining"
        ),

        "classification": classification,

        "confidence_score": result[
            "confidence_score"
        ],

        "reasoning": result[
            "reasoning"
        ],

        "status": batch.status,

        "next_step": (
            "inventory"
            if classification == "valid"
            else "disposal"
        ),
    }


# ============================================================
# RE-VERIFICATION QUEUE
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

    requests = []

    for batch in rows:

        expiry_date = _get_batch_expiry_date(
            batch,
            db,
        )

        requests.append(
            {
                "batch_id": batch.id,
                "medicine_name": batch.medicine_name,
                "quantity": batch.quantity,
                "ngo_id": batch.ngo_id,
                "classification": batch.classification,
                "status": batch.status,
                "confidence_score": batch.confidence_score,

                "expiry_date": (
                    expiry_date.isoformat()
                    if expiry_date
                    else None
                ),

                "original_expiry_date": (
                    batch.original_expiry_date.isoformat()
                    if batch.original_expiry_date
                    else None
                ),

                "sorted_at": (
                    batch.sorted_at.isoformat()
                    if batch.sorted_at
                    else None
                ),

                "requested_at": (
                    batch.redistribution_requested_at.isoformat()
                    if batch.redistribution_requested_at
                    else None
                ),

                "reverification_count": (
                    batch.reverification_count
                ),

                "requires_reverification": True,
            }
        )

    return {
        "success": True,
        "count": len(requests),
        "requests": requests,
    }


# ============================================================
# LEGACY QUEUE ENDPOINT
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

    return reverification_queue(
        db=db,
        user=user,
    )


# ============================================================
# RE-VERIFICATION
# ============================================================

@router.post("/reverify")
def reinspect_medicine(
    req: ReinspectionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role(
            "sorter",
            "admin",
        )
    ),
):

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
                "not found."
            ),
        )

    if batch.status != STATUS_REVERIFICATION_PENDING:
        raise HTTPException(
            status_code=400,
            detail=(
                "This batch is not waiting "
                "for re-verification. "
                f"Current status: {batch.status}."
            ),
        )

    if batch.ngo_id is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "No NGO is associated with "
                "this request."
            ),
        )

    expiry_date = _get_batch_expiry_date(
        batch,
        db,
    )

    result = _classify(
        expiry_date=expiry_date,
        packaging_intact=req.packaging_intact,
        storage_temp_c=req.storage_temp_c,
    )

    classification = result["classification"]

    # --------------------------------------------------------
    # SAFETY DECISION
    # --------------------------------------------------------

    passed = (
        classification == "valid"
        and req.packaging_intact
        and not req.anomaly_detected
        and req.physical_condition.upper()
        not in {
            "DAMAGED",
            "CONTAMINATED",
        }
        and req.label_condition.upper()
        not in {
            "DAMAGED",
            "MISSING",
        }
    )

    now = datetime.utcnow()

    # --------------------------------------------------------
    # SAVE RE-VERIFICATION DATA
    # --------------------------------------------------------

    batch.reverification_count = (
        (batch.reverification_count or 0) + 1
    )

    batch.reverification_result = (
        "PASSED"
        if passed
        else "FAILED"
    )

    batch.reverified_by = user.id
    batch.reverified_at = now

    batch.packaging_intact = (
        req.packaging_intact
    )

    batch.storage_temp_c = (
        req.storage_temp_c
    )

    batch.anomaly_detected = (
        req.anomaly_detected
    )

    batch.physical_condition = (
        req.physical_condition.upper()
    )

    batch.label_condition = (
        req.label_condition.upper()
    )

    batch.reverification_notes = (
        req.inspection_notes
    )

    batch.verification_date = now

    batch.label_version = (
        batch.label_version or 1
    ) + 1

    batch.verification_id = (
        f"RV-{batch.id}-V"
        f"{batch.label_version}"
    )

    batch.verified_expiry_date = (
        datetime.combine(
            expiry_date,
            datetime.min.time(),
        )
        if expiry_date
        else None
    )

    batch.verified_storage_condition = (
        f"{req.storage_temp_c:.1f}°C"
    )

    # --------------------------------------------------------
    # FINAL STATUS
    # --------------------------------------------------------

    if passed:

        batch.status = (
            STATUS_READY_FOR_HANDOVER
        )

        batch.classification = "valid"

    else:

        # Same fix as classify(): disposal.py's queue requires
        # status == IN_STOCK, not DISPOSAL.
        batch.status = STATUS_IN_STOCK

        if classification == "expired":
            batch.classification = "expired"

    # --------------------------------------------------------
    # COMMIT
    # --------------------------------------------------------

    try:

        event_type = (
            "reverification_passed"
            if passed
            else "reverification_failed"
        )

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
                    :event_type,
                    :medicine_name,
                    :quantity,
                    :created_at
                )
                """
            ),
            {
                "event_type": event_type,
                "medicine_name": batch.medicine_name,
                "quantity": batch.quantity,
                "created_at": now,
            },
        )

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
                "action": (
                    "REVERIFICATION_PASSED"
                    if passed
                    else "REVERIFICATION_FAILED"
                ),
                "entity_id": str(batch.id),
                "transaction_id": (
                    f"RV-{batch.id}-"
                    f"{batch.reverification_count}"
                ),
                "actor_role": user.role,
                "created_at": now,
            },
        )

        db.commit()
        db.refresh(batch)

    except Exception as exc:

        db.rollback()

        print(
            f"Re-verification transaction failed: {exc}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Re-verification could not be saved."
            ),
        )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    if passed:

        next_step = "handover"

        message = (
            f"{batch.medicine_name} passed "
            "re-verification and is ready for "
            "final NGO handover."
        )

    else:

        next_step = "disposal"

        message = (
            f"{batch.medicine_name} failed "
            "re-verification and has been moved "
            "to the disposal workflow."
        )

    return {
        "success": True,
        "batch_id": batch.id,
        "medicine_name": batch.medicine_name,
        "quantity": batch.quantity,

        "classification": batch.classification,

        "confidence_score": (
            batch.confidence_score
        ),

        "expiry_date": (
            expiry_date.isoformat()
            if expiry_date
            else None
        ),

        "days_remaining": result.get(
            "days_remaining"
        ),

        "reverification_count": (
            batch.reverification_count
        ),

        "reverification_result": (
            batch.reverification_result
        ),

        "status": batch.status,

        "verification_id": (
            batch.verification_id
        ),

        "next_step": next_step,

        "message": message,
    }