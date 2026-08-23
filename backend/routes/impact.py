"""
Impact & System Activity API

Provides real-time statistics for all portals.

Main responsibilities:

    1. Impact summary
    2. Recent activity
    3. Live workflow counts
    4. Inventory / redistribution / disposal counts

IMPORTANT:
- All statistics are calculated from the database.
- No fake/demo statistics are returned when the database is empty.
- Values are intended to represent the actual application state.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.user import User
from ..services.security import require_role


router = APIRouter(
    prefix="/impact",
    tags=["Impact"],
)


# ============================================================
# HELPER
# ============================================================

def _safe_count(db: Session, query: str, params=None) -> int:
    """
    Execute a COUNT query safely.

    Returns 0 if the query fails.
    """

    try:
        result = db.execute(
            text(query),
            params or {},
        ).scalar()

        return int(result or 0)

    except Exception as exc:
        print(f"Impact count error: {exc}")
        return 0


def _safe_sum(db: Session, query: str, params=None) -> int:
    """
    Execute a SUM query safely.

    Returns 0 if the query fails.
    """

    try:
        result = db.execute(
            text(query),
            params or {},
        ).scalar()

        return int(result or 0)

    except Exception as exc:
        print(f"Impact sum error: {exc}")
        return 0


# ============================================================
# IMPACT SUMMARY
# ============================================================

@router.get("/summary")
def impact_summary(
    db: Session = Depends(get_db),
):
    """
    Return the complete impact summary.

    All values are calculated from the real database.

    Used by:
        - Admin dashboard
        - Impact dashboard
        - Reports
    """

    # --------------------------------------------------------
    # IMPACT LOG TOTALS
    # --------------------------------------------------------

    total_units_collected = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM impact_log
        WHERE event_type = 'collected'
        """,
    )

    total_units_redistributed = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM impact_log
        WHERE event_type = 'redistributed'
        """,
    )

    total_units_disposed = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM impact_log
        WHERE event_type = 'disposed'
        """,
    )

    total_units_sorted = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM impact_log
        WHERE event_type IN (
            'sorted_valid',
            'sorted_expired'
        )
        """,
    )

    total_units_revalidated = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM impact_log
        WHERE event_type = 'revalidated'
        """,
    )

    # --------------------------------------------------------
    # USERS
    # --------------------------------------------------------

    total_citizens = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM users
        WHERE role = 'citizen'
        """,
    )

    total_agents = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM users
        WHERE role = 'agent'
        """,
    )

    total_sorters = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM users
        WHERE role = 'sorter'
        """,
    )

    total_ngos = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM users
        WHERE role = 'ngo'
        """,
    )

    total_admins = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM users
        WHERE role = 'admin'
        """,
    )

    # --------------------------------------------------------
    # DONATIONS
    # --------------------------------------------------------

    total_donations = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM donations
        """,
    )

    pending_pickups = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM donations
        WHERE status IN (
            'PENDING_PICKUP',
            'ASSIGNED'
        )
        """,
    )

    collected_awaiting_sort = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM donations
        WHERE status = 'COLLECTED'
        """,
    )

    sorted_donations = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM donations
        WHERE status = 'SORTED'
        """,
    )

    # --------------------------------------------------------
    # MEDICINE INVENTORY
    # --------------------------------------------------------

    inventory_valid_batches = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE classification = 'valid'
          AND status = 'IN_STOCK'
        """,
    )

    inventory_valid_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE classification = 'valid'
          AND status = 'IN_STOCK'
        """,
    )

    # --------------------------------------------------------
    # NGO REQUESTS
    # --------------------------------------------------------

    pending_ngo_requests = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REQUESTED'
        """,
    )

    pending_ngo_request_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE status = 'REQUESTED'
        """,
    )

    # --------------------------------------------------------
    # REDISTRIBUTED
    # --------------------------------------------------------

    redistributed_batches = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REDISTRIBUTED'
        """,
    )

    redistributed_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE status = 'REDISTRIBUTED'
        """,
    )

    # --------------------------------------------------------
    # DISPOSAL
    # --------------------------------------------------------

    awaiting_disposal_batches = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE classification = 'expired'
          AND status = 'IN_STOCK'
        """,
    )

    awaiting_disposal_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE classification = 'expired'
          AND status = 'IN_STOCK'
        """,
    )

    disposed_batches = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'DISPOSED'
        """,
    )

    disposed_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE status = 'DISPOSED'
        """,
    )

    # --------------------------------------------------------
    # ACTIVE EVENTS
    # --------------------------------------------------------

    active_today = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM impact_log
        WHERE created_at >= datetime('now', '-1 day')
        """,
    )

    # --------------------------------------------------------
    # DERIVED IMPACT VALUES
    # --------------------------------------------------------

    # Application estimate only.
    # This should not be presented as an externally verified
    # financial valuation.

    estimated_value_saved_inr = (
        total_units_redistributed * 45
    )

    # Application estimate:
    # 12 grams/unit -> kilograms.
    weight_redistributed_kg = round(
        (total_units_redistributed * 12) / 1000,
        2,
    )

    weight_safely_disposed_kg = round(
        (total_units_disposed * 12) / 1000,
        2,
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return {
        "success": True,

        # -----------------------------
        # Core impact
        # -----------------------------

        "total_units_collected": total_units_collected,
        "total_units_sorted": total_units_sorted,
        "total_units_revalidated": total_units_revalidated,
        "total_units_redistributed": total_units_redistributed,
        "total_units_disposed": total_units_disposed,

        # -----------------------------
        # Donations
        # -----------------------------

        "total_donations": total_donations,
        "pending_pickups": pending_pickups,
        "collected_awaiting_sort": collected_awaiting_sort,
        "sorted_donations": sorted_donations,

        # -----------------------------
        # Users
        # -----------------------------

        "total_citizens": total_citizens,
        "total_agents": total_agents,
        "total_sorters": total_sorters,
        "total_ngos": total_ngos,
        "total_admins": total_admins,
        "total_ngos_served": total_ngos,

        # -----------------------------
        # Inventory
        # -----------------------------

        "inventory_valid_batches": inventory_valid_batches,
        "inventory_valid_units": inventory_valid_units,

        # -----------------------------
        # NGO workflow
        # -----------------------------

        "pending_ngo_requests": pending_ngo_requests,
        "pending_ngo_request_units": pending_ngo_request_units,

        "redistributed_batches": redistributed_batches,
        "redistributed_units": redistributed_units,

        # -----------------------------
        # Disposal workflow
        # -----------------------------

        "awaiting_disposal_batches": awaiting_disposal_batches,
        "awaiting_disposal_units": awaiting_disposal_units,

        "disposed_batches": disposed_batches,
        "disposed_units": disposed_units,

        # -----------------------------
        # Activity
        # -----------------------------

        "active_today": active_today,

        # -----------------------------
        # Estimated impact
        # -----------------------------

        "estimated_value_saved_inr": estimated_value_saved_inr,

        "weight_redistributed_kg": (
            weight_redistributed_kg
        ),

        "weight_safely_disposed_kg": (
            weight_safely_disposed_kg
        ),

        # -----------------------------
        # Timestamp
        # -----------------------------

        "generated_at": datetime.utcnow().isoformat(),
    }


# ============================================================
# RECENT ACTIVITY
# ============================================================

@router.get("/recent-activity")
def recent_activity(
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    """
    Return the latest real system events.

    No static/demo activity is returned.
    """

    try:

        rows = db.execute(
            text(
                """
                SELECT
                    event_type,
                    medicine_name,
                    quantity,
                    beneficiary_type,
                    created_at
                FROM impact_log
                ORDER BY created_at DESC
                LIMIT :limit
                """
            ),
            {
                "limit": limit,
            },
        ).mappings().all()

        activity = [
            dict(row)
            for row in rows
        ]

        return {
            "success": True,
            "count": len(activity),
            "activity": activity,
        }

    except Exception as exc:

        print(
            f"Recent activity error: {exc}"
        )

        return {
            "success": False,
            "count": 0,
            "activity": [],
        }


# ============================================================
# LIVE COUNTS
# ============================================================

@router.get("/live-counts")
def live_counts(
    db: Session = Depends(get_db),
):
    """
    Lightweight endpoint.

    Frontend portals can poll this endpoint periodically.

    Recommended polling interval:
        10 seconds

    It provides the current workflow state.
    """

    # --------------------------------------------------------
    # PICKUPS
    # --------------------------------------------------------

    pending_pickups = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM donations
        WHERE status IN (
            'PENDING_PICKUP',
            'ASSIGNED'
        )
        """,
    )

    # --------------------------------------------------------
    # SORTING
    # --------------------------------------------------------

    collected_awaiting_sort = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM donations
        WHERE status = 'COLLECTED'
        """,
    )

    # --------------------------------------------------------
    # INVENTORY
    # --------------------------------------------------------

    available_for_ngo = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE classification = 'valid'
          AND status = 'IN_STOCK'
        """,
    )

    available_for_ngo_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE classification = 'valid'
          AND status = 'IN_STOCK'
        """,
    )

    # --------------------------------------------------------
    # NGO REQUESTS
    # --------------------------------------------------------

    awaiting_sorter_confirmation = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REQUESTED'
        """,
    )

    awaiting_sorter_confirmation_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE status = 'REQUESTED'
        """,
    )

    # --------------------------------------------------------
    # DISPOSAL
    # --------------------------------------------------------

    awaiting_disposal = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE classification = 'expired'
          AND status = 'IN_STOCK'
        """,
    )

    awaiting_disposal_units = _safe_sum(
        db,
        """
        SELECT COALESCE(SUM(quantity), 0)
        FROM medicine_batches
        WHERE classification = 'expired'
          AND status = 'IN_STOCK'
        """,
    )

    # --------------------------------------------------------
    # COMPLETED
    # --------------------------------------------------------

    redistributed = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'REDISTRIBUTED'
        """,
    )

    disposed = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM medicine_batches
        WHERE status = 'DISPOSED'
        """,
    )

    # --------------------------------------------------------
    # ACTIVE TODAY
    # --------------------------------------------------------

    active_today = _safe_count(
        db,
        """
        SELECT COUNT(*)
        FROM impact_log
        WHERE created_at >= datetime('now', '-1 day')
        """,
    )

    # --------------------------------------------------------
    # RESPONSE
    # --------------------------------------------------------

    return {
        "success": True,

        "pending_pickups": pending_pickups,

        "collected_awaiting_sort": (
            collected_awaiting_sort
        ),

        "available_for_ngo": available_for_ngo,

        "available_for_ngo_units": (
            available_for_ngo_units
        ),

        "awaiting_sorter_confirmation": (
            awaiting_sorter_confirmation
        ),

        "awaiting_sorter_confirmation_units": (
            awaiting_sorter_confirmation_units
        ),

        "awaiting_disposal": awaiting_disposal,

        "awaiting_disposal_units": (
            awaiting_disposal_units
        ),

        "redistributed": redistributed,

        "disposed": disposed,

        "active_today": active_today,

        "server_time": (
            datetime.utcnow().isoformat()
        ),
    }


# ============================================================
# TRANSACTION HISTORY (admin only)
# ============================================================

@router.get("/transactions")
def transaction_history(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    """
    Unified, chronological feed of every recorded system transaction
    across all 5 portals — sourced from the audit_trail table
    (assign/collect/classify/redistribute/dispose actions with their
    transaction references) merged with impact_log events.

    Admin-only. Used by the admin "Transaction History" page.
    """

    try:
        audit_rows = db.execute(
            text(
                """
                SELECT
                    'audit' AS source,
                    action,
                    entity_type,
                    entity_id,
                    blockchain_hash AS transaction_reference,
                    actor_role,
                    created_at
                FROM audit_trail
                ORDER BY created_at DESC
                LIMIT :limit
                """
            ),
            {"limit": limit},
        ).mappings().all()
    except Exception as exc:
        print(f"Transaction history (audit_trail) error: {exc}")
        audit_rows = []

    try:
        impact_rows = db.execute(
            text(
                """
                SELECT
                    'impact_log' AS source,
                    event_type AS action,
                    'medicine' AS entity_type,
                    medicine_name AS entity_id,
                    NULL AS transaction_reference,
                    beneficiary_type AS actor_role,
                    created_at
                FROM impact_log
                ORDER BY created_at DESC
                LIMIT :limit
                """
            ),
            {"limit": limit},
        ).mappings().all()
    except Exception as exc:
        print(f"Transaction history (impact_log) error: {exc}")
        impact_rows = []

    combined = [dict(row) for row in audit_rows] + [dict(row) for row in impact_rows]

    combined.sort(key=lambda r: r["created_at"] or "", reverse=True)

    return {
        "success": True,
        "count": len(combined[:limit]),
        "transactions": combined[:limit],
    }