"""
Compliance Module
-----------------

Application-level compliance monitoring for the MedReturn system.

Supported workflow:

    Donation
        ↓
    Sorting
        ↓
    IN_STOCK
        ↓
    NGO REQUEST
        ↓
    REQUESTED
        ↓
    REDISTRIBUTED
        ↓
    NGO VERIFICATION
        ↓
    RETURN_REQUESTED
        ↓
    AWAITING_RESORT
        ↓
    RE-SORT / RE-TEST
        ↓
    RESORTED / IN_STOCK
        ↓
    ┌───────────────────────┐
    │                       │
   VALID                 EXPIRED
    │                       │
    ↓                       ↓
NGO redistribution       Disposal

Important:
This module provides APPLICATION-LEVEL compliance verification.

It does NOT claim:
- real CPCB API connectivity
- real blockchain verification
- external regulatory submission
"""

import io
from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from ..database import get_db
from ..models.medicine_batch import MedicineBatch
from ..models.user import User
from ..services.security import require_role


router = APIRouter(
    prefix="/compliance",
    tags=["Compliance"],
)


# ============================================================
# WORKFLOW STATES
# ============================================================

# Normal active workflow states
ACTIVE_STATES = {
    "IN_STOCK",
    "REQUESTED",
}

# Redistribution completed
FINAL_REDISTRIBUTION_STATE = "REDISTRIBUTED"

# Disposal completed
FINAL_DISPOSAL_STATE = "DISPOSED"

# New return/re-sort workflow states
RETURN_STATES = {
    "RETURN_REQUESTED",
    "AWAITING_RESORT",
}

# Optional state used when sorter completes a re-test
RESORTED_STATE = "RESORTED"


# ============================================================
# APPLICATION COMPLIANCE RULES
# ============================================================

COMPLIANCE_RULES = {
    "disposal_documentation": 25,
    "chain_of_custody": 25,
    "redistribution_audit": 20,
    "status_integrity": 15,
    "transaction_traceability": 15,
}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def utc_now() -> datetime:
    """
    Return current UTC datetime.
    """
    return datetime.utcnow()


def safe_table_exists(
    db: Session,
    table_name: str,
) -> bool:
    """
    Safely check whether a database table exists.

    Currently designed for SQLite, which is the database
    used by the current application setup.
    """

    try:
        result = db.execute(
            text(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name = :table_name
                """
            ),
            {
                "table_name": table_name,
            },
        ).first()

        return result is not None

    except Exception:
        return False


def get_count(
    db: Session,
    query: str,
    params: Dict[str, Any] = None,
) -> int:
    """
    Execute a COUNT query safely.
    """

    try:
        result = db.execute(
            text(query),
            params or {},
        ).scalar()

        return int(result or 0)

    except Exception:
        return 0


def get_batch(
    db: Session,
    batch_id: int,
):
    """
    Get medicine batch by ID.
    """

    return (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.id == batch_id
        )
        .first()
    )


# ============================================================
# STATUS HELPERS
# ============================================================

def is_return_workflow(batch: MedicineBatch) -> bool:
    """
    Determine whether the batch is currently involved
    in the NGO return / re-sort workflow.
    """

    return batch.status in RETURN_STATES


def is_final_state(batch: MedicineBatch) -> bool:
    """
    Determine whether the batch has reached a final
    disposition.
    """

    return batch.status in {
        FINAL_REDISTRIBUTION_STATE,
        FINAL_DISPOSAL_STATE,
    }


# ============================================================
# CHAIN OF CUSTODY
# ============================================================

def verify_chain_of_custody(
    db: Session,
    batch: MedicineBatch,
) -> Dict[str, Any]:
    """
    Verify application-level chain of custody.

    Supported states:

        Donation
            ↓
        Sorting
            ↓
        IN_STOCK
            ↓
        REQUESTED
            ↓
        REDISTRIBUTED
            ↓
        RETURN_REQUESTED
            ↓
        AWAITING_RESORT
            ↓
        RESORTED / IN_STOCK
            ↓
        REDISTRIBUTED or DISPOSED

    Intermediate states are NOT treated as failures.

    A batch waiting for NGO request, handover, return,
    or re-sorting is still part of a valid workflow.
    """

    checks = []

    # --------------------------------------------------------
    # Check 1: Donation relationship
    # --------------------------------------------------------

    donation_exists = batch.donation_id is not None

    checks.append(
        {
            "check": "Donation linked",
            "passed": donation_exists,
            "details": (
                f"Donation ID {batch.donation_id}"
                if donation_exists
                else (
                    "No donation linked to batch. "
                    "This may be acceptable for demo batches."
                )
            ),
        }
    )

    # --------------------------------------------------------
    # Check 2: Sorting information
    # --------------------------------------------------------

    sorted_exists = (
        batch.sorted_by is not None
        and batch.sorted_at is not None
        and batch.classification in [
            "valid",
            "expired",
        ]
    )

    checks.append(
        {
            "check": "Sorting recorded",
            "passed": sorted_exists,
            "details": (
                "Sorting actor, timestamp and classification recorded"
                if sorted_exists
                else "Sorting information incomplete"
            ),
        }
    )

    # --------------------------------------------------------
    # Check 3: Workflow state
    # --------------------------------------------------------

    valid_workflow_states = {
        "IN_STOCK",
        "REQUESTED",
        "REDISTRIBUTED",
        "DISPOSED",
        "RETURN_REQUESTED",
        "AWAITING_RESORT",
        "RESORTED",
    }

    workflow_state_valid = (
        batch.status in valid_workflow_states
    )

    if batch.status in RETURN_STATES:
        workflow_details = (
            f"Batch is currently in the NGO return/re-sort workflow: "
            f"{batch.status}"
        )

    elif batch.status == "REQUESTED":
        workflow_details = (
            "NGO redistribution request is awaiting sorter handover"
        )

    elif batch.status == "IN_STOCK":
        workflow_details = (
            "Batch is currently available in inventory"
        )

    elif batch.status == "REDISTRIBUTED":
        workflow_details = (
            "Batch has been successfully redistributed to NGO"
        )

    elif batch.status == "DISPOSED":
        workflow_details = (
            "Batch has been sent through disposal workflow"
        )

    elif batch.status == "RESORTED":
        workflow_details = (
            "Batch has completed re-sorting/re-testing"
        )

    else:
        workflow_details = (
            f"Unknown workflow state: {batch.status}"
        )

    checks.append(
        {
            "check": "Workflow state integrity",
            "passed": workflow_state_valid,
            "details": workflow_details,
        }
    )

    # --------------------------------------------------------
    # Check 4: Classification/status consistency
    # --------------------------------------------------------

    classification_valid = True

    classification_message = (
        "Classification and workflow status are consistent"
    )

    # Expired medicine must never be redistributed.
    if (
        batch.classification == "expired"
        and batch.status == "REDISTRIBUTED"
    ):
        classification_valid = False

        classification_message = (
            "Expired medicine cannot be redistributed"
        )

    # Valid medicine should not normally be disposed.
    elif (
        batch.classification == "valid"
        and batch.status == "DISPOSED"
    ):
        classification_valid = False

        classification_message = (
            "Valid medicine should not be disposed "
            "without an exception workflow"
        )

    # Unknown classification is invalid.
    elif batch.classification not in {
        "valid",
        "expired",
    }:
        classification_valid = False

        classification_message = (
            f"Unknown classification: {batch.classification}"
        )

    # A return/re-sort state is allowed for a previously
    # redistributed valid medicine.
    elif batch.status in RETURN_STATES:
        if batch.classification != "valid":
            classification_valid = False

            classification_message = (
                "Only valid redistributed medicine should "
                "enter the NGO return/re-sort workflow"
            )
        else:
            classification_message = (
                "Valid medicine is undergoing NGO return "
                "and re-testing workflow"
            )

    checks.append(
        {
            "check": "Classification integrity",
            "passed": classification_valid,
            "details": classification_message,
        }
    )

    # --------------------------------------------------------
    # Check 5: Final disposition information
    # --------------------------------------------------------

    if batch.status in {
        "IN_STOCK",
        "REQUESTED",
        "RETURN_REQUESTED",
        "AWAITING_RESORT",
        "RESORTED",
    }:
        final_disposition_passed = True

        final_disposition_details = (
            f"Batch is in an active/intermediate workflow state: "
            f"{batch.status}"
        )

    elif batch.status == "REDISTRIBUTED":
        final_disposition_passed = (
            batch.ngo_id is not None
            and batch.redistributed_at is not None
        )

        final_disposition_details = (
            "NGO and redistribution timestamp recorded"
            if final_disposition_passed
            else "Redistribution information incomplete"
        )

    elif batch.status == "DISPOSED":
        final_disposition_passed = (
            bool(batch.disposal_facility)
            and batch.disposed_at is not None
        )

        final_disposition_details = (
            "Disposal facility and timestamp recorded"
            if final_disposition_passed
            else "Disposal information incomplete"
        )

    else:
        final_disposition_passed = False

        final_disposition_details = (
            f"Unknown status: {batch.status}"
        )

    checks.append(
        {
            "check": "Disposition/workflow information",
            "passed": final_disposition_passed,
            "details": final_disposition_details,
        }
    )

    passed = sum(
        1
        for check in checks
        if check["passed"]
    )

    total = len(checks)

    score = (
        round(
            (passed / total) * 100,
            1,
        )
        if total
        else 0
    )

    return {
        "score": score,
        "passed": passed,
        "total": total,
        "status": (
            "Compliant"
            if score >= 90
            else "Review Required"
        ),
        "checks": checks,
    }


# ============================================================
# DISPOSAL COMPLIANCE
# ============================================================

def verify_disposal_compliance(
    db: Session,
    batch: MedicineBatch,
) -> Dict[str, Any]:
    """
    Verify application-level disposal documentation.

    Requirements:

    - Classification = expired
    - Status = DISPOSED
    - Facility recorded
    - Disposal timestamp recorded
    - Transaction reference recorded
    """

    checks = []

    # --------------------------------------------------------
    # Classification
    # --------------------------------------------------------

    is_expired = (
        batch.classification == "expired"
    )

    checks.append(
        {
            "check": "Expired classification",
            "passed": is_expired,
            "details": (
                "Batch classified as expired"
                if is_expired
                else f"Classification: {batch.classification}"
            ),
        }
    )

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    is_disposed = (
        batch.status == "DISPOSED"
    )

    checks.append(
        {
            "check": "Disposal status",
            "passed": is_disposed,
            "details": f"Status: {batch.status}",
        }
    )

    # --------------------------------------------------------
    # Facility
    # --------------------------------------------------------

    facility_recorded = bool(
        batch.disposal_facility
        and batch.disposal_facility.strip()
    )

    checks.append(
        {
            "check": "Disposal facility recorded",
            "passed": facility_recorded,
            "details": (
                batch.disposal_facility
                if facility_recorded
                else "No disposal facility recorded"
            ),
        }
    )

    # --------------------------------------------------------
    # Timestamp
    # --------------------------------------------------------

    disposal_timestamp = (
        batch.disposed_at is not None
    )

    checks.append(
        {
            "check": "Disposal timestamp recorded",
            "passed": disposal_timestamp,
            "details": (
                str(batch.disposed_at)
                if disposal_timestamp
                else "No disposal timestamp"
            ),
        }
    )

    # --------------------------------------------------------
    # Transaction
    # --------------------------------------------------------

    transaction_recorded = bool(
        batch.blockchain_tx_id
        and batch.blockchain_tx_id.strip()
    )

    checks.append(
        {
            "check": "Transaction reference recorded",
            "passed": transaction_recorded,
            "details": (
                batch.blockchain_tx_id
                if transaction_recorded
                else "No transaction reference"
            ),
        }
    )

    passed = sum(
        1
        for check in checks
        if check["passed"]
    )

    total = len(checks)

    score = (
        round(
            (passed / total) * 100,
            1,
        )
        if total
        else 0
    )

    return {
        "score": score,
        "passed": passed,
        "total": total,
        "status": (
            "Compliant"
            if score >= 90
            else "Review Required"
        ),
        "checks": checks,
    }


# ============================================================
# REDISTRIBUTION AUDIT
# ============================================================

def verify_redistribution_audit(
    db: Session,
    batch: MedicineBatch,
) -> Dict[str, Any]:
    """
    Verify NGO redistribution documentation.

    A batch that is still in REQUESTED state is considered
    an active workflow, not a failed redistribution.

    For a completed REDISTRIBUTED batch, NGO, timestamp and
    transaction reference must be recorded.
    """

    checks = []

    # --------------------------------------------------------
    # Classification
    # --------------------------------------------------------

    valid_classification = (
        batch.classification == "valid"
    )

    checks.append(
        {
            "check": "Valid classification",
            "passed": valid_classification,
            "details": (
                "Medicine classified as valid"
                if valid_classification
                else f"Classification: {batch.classification}"
            ),
        }
    )

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    status_valid = batch.status in {
        "REQUESTED",
        "REDISTRIBUTED",
        "RETURN_REQUESTED",
        "AWAITING_RESORT",
    }

    checks.append(
        {
            "check": "Redistribution workflow status",
            "passed": status_valid,
            "details": (
                f"Current redistribution workflow state: "
                f"{batch.status}"
                if status_valid
                else f"Unexpected status: {batch.status}"
            ),
        }
    )

    # --------------------------------------------------------
    # NGO
    # --------------------------------------------------------

    ngo_recorded = (
        batch.ngo_id is not None
    )

    checks.append(
        {
            "check": "NGO recorded",
            "passed": ngo_recorded,
            "details": (
                f"NGO user ID: {batch.ngo_id}"
                if ngo_recorded
                else "No NGO recorded"
            ),
        }
    )

    # --------------------------------------------------------
    # Redistribution timestamp
    # --------------------------------------------------------

    if batch.status == "REQUESTED":
        timestamp_passed = True

        timestamp_details = (
            "Handover is still pending; "
            "redistribution timestamp is not required yet"
        )

    elif batch.status in {
        "RETURN_REQUESTED",
        "AWAITING_RESORT",
    }:
        timestamp_passed = (
            batch.redistributed_at is not None
        )

        timestamp_details = (
            "Previous redistribution timestamp recorded"
            if timestamp_passed
            else (
                "Return/re-sort workflow exists but "
                "original redistribution timestamp is missing"
            )
        )

    else:
        timestamp_passed = (
            batch.redistributed_at is not None
        )

        timestamp_details = (
            str(batch.redistributed_at)
            if timestamp_passed
            else "No redistribution timestamp"
        )

    checks.append(
        {
            "check": "Redistribution timestamp",
            "passed": timestamp_passed,
            "details": timestamp_details,
        }
    )

    # --------------------------------------------------------
    # Transaction
    # --------------------------------------------------------

    if batch.status == "REQUESTED":
        transaction_passed = True

        transaction_details = (
            "Transaction reference will be generated "
            "when sorter confirms handover"
        )

    else:
        transaction_passed = bool(
            batch.blockchain_tx_id
            and batch.blockchain_tx_id.strip()
        )

        transaction_details = (
            batch.blockchain_tx_id
            if transaction_passed
            else "No transaction reference"
        )

    checks.append(
        {
            "check": "Transaction reference",
            "passed": transaction_passed,
            "details": transaction_details,
        }
    )

    passed = sum(
        1
        for check in checks
        if check["passed"]
    )

    total = len(checks)

    score = (
        round(
            (passed / total) * 100,
            1,
        )
        if total
        else 0
    )

    return {
        "score": score,
        "passed": passed,
        "total": total,
        "status": (
            "Compliant"
            if score >= 90
            else "Review Required"
        ),
        "checks": checks,
    }


# ============================================================
# RETURN / RE-SORT COMPLIANCE
# ============================================================

def verify_return_resort_workflow(
    db: Session,
    batch: MedicineBatch,
) -> Dict[str, Any]:
    """
    Verify NGO return / re-sort workflow.

    This function is intentionally tolerant of the current
    MedicineBatch schema.

    Current expected states:

        RETURN_REQUESTED
              ↓
        AWAITING_RESORT
              ↓
        RESORTED
              ↓
        IN_STOCK

    The detailed return actor/request timestamp should be
    added to MedicineBatch in the next schema update.
    """

    checks = []

    # --------------------------------------------------------
    # Valid classification
    # --------------------------------------------------------

    classification_valid = (
        batch.classification == "valid"
    )

    checks.append(
        {
            "check": "Returned medicine originally valid",
            "passed": classification_valid,
            "details": (
                "Batch was classified as valid"
                if classification_valid
                else (
                    "Only valid medicine should enter "
                    "NGO return/re-sort workflow"
                )
            ),
        }
    )

    # --------------------------------------------------------
    # NGO
    # --------------------------------------------------------

    ngo_recorded = (
        batch.ngo_id is not None
    )

    checks.append(
        {
            "check": "Returning NGO recorded",
            "passed": ngo_recorded,
            "details": (
                f"NGO ID: {batch.ngo_id}"
                if ngo_recorded
                else "NGO information missing"
            ),
        }
    )

    # --------------------------------------------------------
    # Valid return state
    # --------------------------------------------------------

    state_valid = (
        batch.status in {
            "RETURN_REQUESTED",
            "AWAITING_RESORT",
            "RESORTED",
            "IN_STOCK",
        }
    )

    checks.append(
        {
            "check": "Return/re-sort workflow state",
            "passed": state_valid,
            "details": (
                f"Current state: {batch.status}"
                if state_valid
                else (
                    f"Invalid return workflow state: "
                    f"{batch.status}"
                )
            ),
        }
    )

    # --------------------------------------------------------
    # Previous redistribution
    # --------------------------------------------------------

    previous_redistribution = (
        batch.redistributed_at is not None
    )

    checks.append(
        {
            "check": "Original redistribution recorded",
            "passed": previous_redistribution,
            "details": (
                "Original redistribution timestamp exists"
                if previous_redistribution
                else (
                    "Original redistribution timestamp "
                    "has not been recorded"
                )
            ),
        }
    )

    passed = sum(
        1
        for check in checks
        if check["passed"]
    )

    total = len(checks)

    score = (
        round(
            (passed / total) * 100,
            1,
        )
        if total
        else 0
    )

    return {
        "score": score,
        "passed": passed,
        "total": total,
        "status": (
            "Compliant"
            if score >= 90
            else "Review Required"
        ),
        "checks": checks,
    }


# ============================================================
# TRANSACTION TRACEABILITY
# ============================================================

def verify_transaction_traceability(
    db: Session,
    batch: MedicineBatch,
) -> Dict[str, Any]:
    """
    Verify application transaction reference.

    This checks the application audit trail only.

    It does NOT verify a real Hyperledger or Ethereum
    transaction.
    """

    checks = []

    tx_id = batch.blockchain_tx_id

    transaction_exists = bool(
        tx_id
        and tx_id.strip()
    )

    audit_exists = False

    if (
        transaction_exists
        and safe_table_exists(
            db,
            "audit_trail",
        )
    ):
        try:
            audit_exists = (
                db.execute(
                    text(
                        """
                        SELECT COUNT(*)
                        FROM audit_trail
                        WHERE blockchain_hash = :tx_id
                        """
                    ),
                    {
                        "tx_id": tx_id,
                    },
                ).scalar()
                or 0
            ) > 0

        except Exception:
            audit_exists = False

    checks.append(
        {
            "check": "Transaction reference exists",
            "passed": transaction_exists,
            "details": (
                tx_id
                if transaction_exists
                else "Missing"
            ),
        }
    )

    checks.append(
        {
            "check": "Audit trail reference exists",
            "passed": audit_exists,
            "details": (
                "Matching audit record found"
                if audit_exists
                else (
                    "No matching audit record found"
                )
            ),
        }
    )

    passed = sum(
        1
        for check in checks
        if check["passed"]
    )

    total = len(checks)

    score = (
        round(
            (passed / total) * 100,
            1,
        )
        if total
        else 0
    )

    return {
        "score": score,
        "passed": passed,
        "total": total,
        "status": (
            "Compliant"
            if score >= 90
            else "Review Required"
        ),
        "checks": checks,
    }


# ============================================================
# BATCH COMPLIANCE
# ============================================================

def generate_batch_compliance(
    db: Session,
    batch: MedicineBatch,
) -> Dict[str, Any]:

    chain = verify_chain_of_custody(
        db,
        batch,
    )

    # --------------------------------------------------------
    # Choose operational verification based on workflow
    # --------------------------------------------------------

    if batch.status in RETURN_STATES:
        operational = verify_return_resort_workflow(
            db,
            batch,
        )

    elif batch.classification == "expired":
        operational = verify_disposal_compliance(
            db,
            batch,
        )

    elif batch.classification == "valid":
        operational = verify_redistribution_audit(
            db,
            batch,
        )

    else:
        operational = {
            "score": 0,
            "passed": 0,
            "total": 1,
            "status": "Review Required",
            "checks": [
                {
                    "check": "Medicine classification",
                    "passed": False,
                    "details": (
                        "Batch has not been classified"
                    ),
                }
            ],
        }

    # --------------------------------------------------------
    # Transaction traceability
    # --------------------------------------------------------

    traceability = verify_transaction_traceability(
        db,
        batch,
    )

    # --------------------------------------------------------
    # Intermediate workflow states do not require a final
    # transaction yet.
    # --------------------------------------------------------

    if batch.status in {
        "IN_STOCK",
        "REQUESTED",
        "RETURN_REQUESTED",
        "AWAITING_RESORT",
        "RESORTED",
    }:
        transaction_weight = 0.10
        chain_weight = 0.45
        operational_weight = 0.45

    else:
        transaction_weight = 0.25
        chain_weight = 0.35
        operational_weight = 0.40

    final_score = round(
        (
            chain["score"] * chain_weight
            + operational["score"] * operational_weight
            + traceability["score"] * transaction_weight
        ),
        1,
    )

    return {
        "batch_id": batch.id,
        "medicine_name": batch.medicine_name,
        "classification": batch.classification,
        "status": batch.status,

        "workflow_stage": (
            "RETURN_AND_RESORT"
            if batch.status in RETURN_STATES
            else (
                "REDISTRIBUTION"
                if batch.status in {
                    "REQUESTED",
                    "REDISTRIBUTED",
                }
                else (
                    "DISPOSAL"
                    if batch.status == "DISPOSED"
                    else "INVENTORY"
                )
            )
        ),

        "final_score": final_score,

        "status_label": (
            "Compliant"
            if final_score >= 90
            else "Review Required"
        ),

        "chain_of_custody": chain,

        "operational_compliance": operational,

        "transaction_traceability": traceability,
    }


# ============================================================
# SYSTEM-WIDE COMPLIANCE REPORT
# ============================================================

@router.get("/report")
def compliance_report(
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role("admin")
    ),
):
    """
    Generate complete application-level compliance report.

    Admin only.
    """

    # --------------------------------------------------------
    # Counts
    # --------------------------------------------------------

    total_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        """,
    )

    expired_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE classification = 'expired'
        """,
    )

    disposed_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'DISPOSED'
        """,
    )

    redistributed_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REDISTRIBUTED'
        """,
    )

    return_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status IN (
            'RETURN_REQUESTED',
            'AWAITING_RESORT'
        )
        """,
    )

    in_stock_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status IN (
            'IN_STOCK',
            'RESORTED'
        )
        """,
    )

    requested_batches = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REQUESTED'
        """,
    )

    # --------------------------------------------------------
    # Disposal documentation
    # --------------------------------------------------------

    properly_disposed = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'DISPOSED'
          AND disposal_facility IS NOT NULL
          AND disposed_at IS NOT NULL
        """,
    )

    # --------------------------------------------------------
    # Redistribution documentation
    # --------------------------------------------------------

    properly_redistributed = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REDISTRIBUTED'
          AND ngo_id IS NOT NULL
          AND redistributed_at IS NOT NULL
        """,
    )

    # --------------------------------------------------------
    # Transactions
    # --------------------------------------------------------

    transactions_recorded = get_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE blockchain_tx_id IS NOT NULL
        """,
    )

    # --------------------------------------------------------
    # Scores
    # --------------------------------------------------------

    disposal_score = (
        round(
            properly_disposed
            / expired_batches
            * 100,
            1,
        )
        if expired_batches
        else 100.0
    )

    redistribution_score = (
        round(
            properly_redistributed
            / redistributed_batches
            * 100,
            1,
        )
        if redistributed_batches
        else 100.0
    )

    transaction_score = (
        round(
            transactions_recorded
            / total_batches
            * 100,
            1,
        )
        if total_batches
        else 100.0
    )

    # --------------------------------------------------------
    # Chain of custody
    # --------------------------------------------------------

    chain_score = 100.0

    if total_batches:

        batches = (
            db.query(MedicineBatch)
            .all()
        )

        chain_scores = []

        for batch in batches:

            result = verify_chain_of_custody(
                db,
                batch,
            )

            chain_scores.append(
                result["score"]
            )

        if chain_scores:

            chain_score = round(
                sum(chain_scores)
                / len(chain_scores),
                1,
            )

    # --------------------------------------------------------
    # Return workflow score
    # --------------------------------------------------------

    return_workflow_score = 100.0

    if return_batches:

        return_batches_objects = (
            db.query(MedicineBatch)
            .filter(
                MedicineBatch.status.in_(
                    [
                        "RETURN_REQUESTED",
                        "AWAITING_RESORT",
                    ]
                )
            )
            .all()
        )

        scores = []

        for batch in return_batches_objects:

            result = verify_return_resort_workflow(
                db,
                batch,
            )

            scores.append(
                result["score"]
            )

        if scores:
            return_workflow_score = round(
                sum(scores) / len(scores),
                1,
            )

    # --------------------------------------------------------
    # Final score
    # --------------------------------------------------------

    final_score = round(
        (
            disposal_score * 0.25
            + redistribution_score * 0.20
            + transaction_score * 0.15
            + chain_score * 0.25
            + return_workflow_score * 0.15
        ),
        1,
    )

    overall_status = (
        "Compliant"
        if final_score >= 90
        else "Review Required"
    )

    return {
        "success": True,

        "generated_at": utc_now().isoformat(),

        "report_type": (
            "Application Compliance Report"
        ),

        "scope": {
            "description": (
                "Application-level compliance monitoring "
                "based on MedReturn workflow records."
            ),
            "external_cpcb_api": False,
            "external_blockchain_verification": False,
            "external_regulatory_submission": False,
        },

        "summary": {
            "total_batches": total_batches,
            "expired_batches": expired_batches,
            "disposed_batches": disposed_batches,
            "redistributed_batches": redistributed_batches,

            "in_stock_batches": in_stock_batches,
            "requested_batches": requested_batches,
            "return_resort_batches": return_batches,

            "transactions_recorded": transactions_recorded,
        },

        "sections": [

            {
                "label": "Disposal Documentation",

                "status": (
                    "Compliant"
                    if disposal_score >= 90
                    else "Review Required"
                ),

                "score": disposal_score,

                "details": (
                    f"{properly_disposed}/"
                    f"{expired_batches} "
                    "expired batches have complete "
                    "disposal records."
                ),
            },

            {
                "label": "Chain of Custody",

                "status": (
                    "Compliant"
                    if chain_score >= 90
                    else "Review Required"
                ),

                "score": chain_score,

                "details": (
                    "Verified using donation, sorting, "
                    "classification, inventory, NGO "
                    "redistribution, return/re-sort and "
                    "final-disposition records."
                ),
            },

            {
                "label": "NGO Redistribution Audit",

                "status": (
                    "Compliant"
                    if redistribution_score >= 90
                    else "Review Required"
                ),

                "score": redistribution_score,

                "details": (
                    f"{properly_redistributed}/"
                    f"{redistributed_batches} "
                    "redistributed batches contain "
                    "NGO and timestamp records."
                ),
            },

            {
                "label": "Return and Re-Sort Workflow",

                "status": (
                    "Compliant"
                    if return_workflow_score >= 90
                    else "Review Required"
                ),

                "score": return_workflow_score,

                "details": (
                    f"{return_batches} batches are currently "
                    "being processed through the NGO "
                    "return/re-sort workflow."
                ),
            },

            {
                "label": "Transaction Traceability",

                "status": (
                    "Compliant"
                    if transaction_score >= 90
                    else "Review Required"
                ),

                "score": transaction_score,

                "details": (
                    f"{transactions_recorded}/"
                    f"{total_batches} batches have "
                    "application transaction references."
                ),
            },
        ],

        "overall": {
            "score": final_score,
            "status": overall_status,
        },

        "workflow": {
            "supported_states": [
                "IN_STOCK",
                "REQUESTED",
                "REDISTRIBUTED",
                "RETURN_REQUESTED",
                "AWAITING_RESORT",
                "RESORTED",
                "DISPOSED",
            ],

            "return_resort_flow": [
                "REDISTRIBUTED",
                "RETURN_REQUESTED",
                "AWAITING_RESORT",
                "RESORTED",
                "IN_STOCK",
            ],
        },

        "limitations": [
            "No external CPCB API is connected.",
            "Transaction IDs are application-generated references.",
            "No real blockchain network is queried.",
            "No external regulatory submission is performed.",
            "Return/re-sort audit metadata requires the corresponding "
            "MedicineBatch workflow fields and endpoints."
        ],
    }


# ============================================================
# BATCH COMPLIANCE API
# ============================================================

@router.get("/batch/{batch_id}")
def batch_compliance_report(
    batch_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role("admin")
    ),
):
    """
    Return detailed compliance verification
    for one medicine batch.
    """

    batch = get_batch(
        db,
        batch_id,
    )

    if not batch:
        raise HTTPException(
            status_code=404,
            detail="Medicine batch not found.",
        )

    return {
        "success": True,
        "generated_at": utc_now().isoformat(),

        "report": generate_batch_compliance(
            db,
            batch,
        ),
    }


# ============================================================
# PDF REPORT
# ============================================================

@router.get("/report/pdf")
def compliance_pdf(
    batch_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_role("admin")
    ),
):
    """
    Generate a detailed PDF compliance report for one batch.
    """

    batch = get_batch(
        db,
        batch_id,
    )

    if not batch:
        raise HTTPException(
            status_code=404,
            detail="Medicine batch not found.",
        )

    report = generate_batch_compliance(
        db,
        batch,
    )

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=(
            f"MedReturn Compliance Report "
            f"- Batch {batch_id}"
        ),
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ComplianceTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=10,
    )

    heading_style = ParagraphStyle(
        "ComplianceHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=12,
        spaceAfter=8,
    )

    story: List[Any] = []

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "MEDRETURN",
            title_style,
        )
    )

    story.append(
        Paragraph(
            "APPLICATION COMPLIANCE AUDIT REPORT",
            styles["Heading2"],
        )
    )

    story.append(
        Paragraph(
            "Application-level compliance, traceability "
            "and return/re-sort workflow report",
            styles["Normal"],
        )
    )

    story.append(
        Spacer(1, 8)
    )

    metadata = [
        ["Batch ID", str(batch.id)],
        ["Medicine", str(batch.medicine_name)],
        ["Quantity", str(batch.quantity)],
        ["Classification", str(batch.classification)],
        ["Current Status", str(batch.status)],
        [
            "Workflow Stage",
            str(report.get("workflow_stage", "Unknown")),
        ],
        [
            "Generated",
            utc_now().strftime(
                "%Y-%m-%d %H:%M UTC"
            ),
        ],
    ]

    metadata_table = Table(
        metadata,
        colWidths=[
            50 * mm,
            125 * mm,
        ],
    )

    metadata_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#0f766e"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (0, -1),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (0, -1),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE",
                ),
            ]
        )
    )

    story.append(metadata_table)

    # --------------------------------------------------------
    # Overall score
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Overall Compliance",
            heading_style,
        )
    )

    score_table = Table(
        [
            [
                "Compliance Score",
                "Status",
            ],
            [
                f"{report['final_score']} / 100",
                report["status_label"],
            ],
        ],
        colWidths=[
            85 * mm,
            90 * mm,
        ],
    )

    score_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0f766e"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (-1, 1),
                    "Helvetica-Bold",
                ),
                (
                    "ALIGN",
                    (0, 0),
                    (-1, -1),
                    "CENTER",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),
                (
                    "FONTSIZE",
                    (0, 1),
                    (-1, 1),
                    13,
                ),
            ]
        )
    )

    story.append(score_table)

    # --------------------------------------------------------
    # Chain of custody
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "1. Chain-of-Custody Verification",
            heading_style,
        )
    )

    chain = report[
        "chain_of_custody"
    ]

    chain_data = [
        [
            "Verification",
            "Result",
            "Details",
        ],
    ]

    for check in chain["checks"]:

        chain_data.append(
            [
                check["check"],
                (
                    "PASS"
                    if check["passed"]
                    else "FAIL"
                ),
                check["details"],
            ]
        )

    chain_table = Table(
        chain_data,
        colWidths=[
            55 * mm,
            25 * mm,
            95 * mm,
        ],
        repeatRows=1,
    )

    chain_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0f766e"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
            ]
        )
    )

    story.append(chain_table)

    # --------------------------------------------------------
    # Operational compliance
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "2. Operational Compliance",
            heading_style,
        )
    )

    operational = report[
        "operational_compliance"
    ]

    operational_data = [
        [
            "Verification",
            "Result",
            "Details",
        ],
    ]

    for check in operational["checks"]:

        operational_data.append(
            [
                check["check"],
                (
                    "PASS"
                    if check["passed"]
                    else "FAIL"
                ),
                check["details"],
            ]
        )

    operational_table = Table(
        operational_data,
        colWidths=[
            55 * mm,
            25 * mm,
            95 * mm,
        ],
        repeatRows=1,
    )

    operational_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0f766e"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
            ]
        )
    )

    story.append(
        operational_table
    )

    # --------------------------------------------------------
    # Transaction traceability
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "3. Transaction Traceability",
            heading_style,
        )
    )

    traceability = report[
        "transaction_traceability"
    ]

    trace_data = [
        [
            "Verification",
            "Result",
            "Details",
        ],
    ]

    for check in traceability["checks"]:

        trace_data.append(
            [
                check["check"],
                (
                    "PASS"
                    if check["passed"]
                    else "FAIL"
                ),
                check["details"],
            ]
        )

    trace_table = Table(
        trace_data,
        colWidths=[
            55 * mm,
            25 * mm,
            95 * mm,
        ],
        repeatRows=1,
    )

    trace_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0f766e"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
            ]
        )
    )

    story.append(
        trace_table
    )

    # --------------------------------------------------------
    # Return/re-sort information
    # --------------------------------------------------------

    if batch.status in RETURN_STATES:

        story.append(
            Paragraph(
                "4. NGO Return / Re-Sort Workflow",
                heading_style,
            )
        )

        return_data = [
            [
                "Field",
                "Value",
            ],
            [
                "Current State",
                str(batch.status),
            ],
            [
                "NGO ID",
                str(
                    batch.ngo_id
                    or "Not recorded"
                ),
            ],
            [
                "Original Redistribution",
                str(
                    batch.redistributed_at
                    or "Not recorded"
                ),
            ],
            [
                "Required Next Step",
                (
                    "Sorter must re-test the returned "
                    "medicine before it can return to inventory."
                ),
            ],
        ]

        return_table = Table(
            return_data,
            colWidths=[
                65 * mm,
                110 * mm,
            ],
            repeatRows=1,
        )

        return_table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#0f766e"),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.4,
                        colors.grey,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                ]
            )
        )

        story.append(
            return_table
        )

    # --------------------------------------------------------
    # Stored database information
    # --------------------------------------------------------

    story.append(
        Paragraph(
            (
                "5. Stored Batch Information"
                if batch.status in RETURN_STATES
                else "4. Stored Batch Information"
            ),
            heading_style,
        )
    )

    stored_data = [
        [
            "Field",
            "Value",
        ],
        [
            "Donation ID",
            str(
                batch.donation_id
                or "Not recorded"
            ),
        ],
        [
            "Sorted By",
            str(
                batch.sorted_by
                or "Not recorded"
            ),
        ],
        [
            "Sorted At",
            str(
                batch.sorted_at
                or "Not recorded"
            ),
        ],
        [
            "NGO ID",
            str(
                batch.ngo_id
                or "Not applicable"
            ),
        ],
        [
            "Redistributed At",
            str(
                batch.redistributed_at
                or "Not applicable"
            ),
        ],
        [
            "Disposal Facility",
            str(
                batch.disposal_facility
                or "Not applicable"
            ),
        ],
        [
            "Disposed At",
            str(
                batch.disposed_at
                or "Not applicable"
            ),
        ],
        [
            "Transaction Reference",
            str(
                batch.blockchain_tx_id
                or "Not recorded"
            ),
        ],
    ]

    stored_table = Table(
        stored_data,
        colWidths=[
            65 * mm,
            110 * mm,
        ],
        repeatRows=1,
    )

    stored_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0f766e"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
            ]
        )
    )

    story.append(
        stored_table
    )

    # --------------------------------------------------------
    # Important limitation
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Important System Limitation",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            "This report represents application-level compliance "
            "verification. It does not constitute an official CPCB "
            "certificate. The application does not currently connect "
            "to an external CPCB regulatory API, external blockchain "
            "network, or external regulatory submission system. "
            "Transaction IDs shown in this report are application "
            "audit references. The NGO return/re-sort workflow is "
            "also application-level until its dedicated database "
            "fields and audit endpoints are implemented.",
            styles["Normal"],
        )
    )

    document.build(story)

    buffer.seek(0)

    filename = (
        f"MedReturn_Compliance_Batch_{batch_id}.pdf"
    )

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        },
    )