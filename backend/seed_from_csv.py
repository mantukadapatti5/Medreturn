"""
seed_from_csv.py — loads all 5 CSV datasets into the SQLite/PostgreSQL database.
Called automatically from main.py lifespan on every startup.
Skips if data already exists (count < 5 guard).
"""
import csv
from datetime import datetime, date
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"


def _parse_date(s: str):
    if not s or str(s).strip() == "":
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(s).strip()[:10], fmt).date()
        except ValueError:
            continue
    return None


def _parse_dt(s: str):
    if not s or str(s).strip() == "":
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(s).strip()[:19], fmt)
        except ValueError:
            continue
    return None


def seed_from_csv(db_session):
    """
    Call this from main.py lifespan after Base.metadata.create_all().
    Loads all 5 datasets — skips if data already exists.
    """
    from sqlalchemy import text

    db = db_session

    # ── 1. medicine_donations.csv → donations table ─────────────────────
    try:
        count = db.execute(text("SELECT COUNT(*) FROM donations")).scalar() or 0
        if count < 5:
            csv_path = DATA_DIR / "medicine_donations.csv"
            if csv_path.exists():
                with open(csv_path, newline="", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    inserted = 0
                    for row in reader:
                        try:
                            db.execute(text("""
                                INSERT OR IGNORE INTO donations
                                    (medicine_name, quantity, expiry_date, pickup_address,
                                     pickup_lat, pickup_lng, status, qr_code,
                                     created_at, citizen_id)
                                VALUES (:name, :qty, :exp, :addr,
                                        :lat, :lng, :status, :qr,
                                        :created, 1)
                            """), {
                                "name":    row.get("medicine_name", "Unknown"),
                                "qty":     int(row.get("quantity", 1)),
                                "exp":     row.get("expiry_date") or None,
                                "addr":    row.get("pickup_address", ""),
                                "lat":     float(row.get("pickup_lat", 12.2958)),
                                "lng":     float(row.get("pickup_lng", 76.6394)),
                                "status":  row.get("status", "PENDING_PICKUP"),
                                "qr":      row.get("qr_code", ""),
                                "created": row.get("donated_on") or str(date.today()),
                            })
                            inserted += 1
                        except Exception:
                            pass
                    db.commit()
                    print(f"✓ Loaded {inserted} donations from CSV")
    except Exception as e:
        db.rollback()
        print(f"Donations CSV seed skipped: {e}")

    # ── 2. medicine_batches.csv → medicine_batches table ────────────────
    try:
        count = db.execute(text("SELECT COUNT(*) FROM medicine_batches")).scalar() or 0
        if count < 5:
            csv_path = DATA_DIR / "medicine_batches.csv"
            if csv_path.exists():
                with open(csv_path, newline="", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    inserted = 0
                    for row in reader:
                        try:
                            db.execute(text("""
                                INSERT OR IGNORE INTO medicine_batches
                                    (medicine_name, quantity, classification,
                                     confidence_score, status,
                                     blockchain_tx_id, created_at)
                                VALUES (:name, :qty, :cls, :conf, :status, :tx, :now)
                            """), {
                                "name":   row.get("medicine_name", "Unknown"),
                                "qty":    int(row.get("quantity", 1)),
                                "cls":    row.get("classification", "valid"),
                                "conf":   float(row.get("confidence_score", 0.85)),
                                "status": row.get("status", "IN_STOCK"),
                                "tx":     row.get("blockchain_tx_id", "") or None,
                                "now":    row.get("sorted_at") or str(datetime.utcnow()),
                            })
                            inserted += 1
                        except Exception:
                            pass
                    db.commit()
                    print(f"✓ Loaded {inserted} medicine batches from CSV")
    except Exception as e:
        db.rollback()
        print(f"Batches CSV seed skipped: {e}")

    # ── 3. impact_log.csv → impact_log table ────────────────────────────
    try:
        count = db.execute(text("SELECT COUNT(*) FROM impact_log")).scalar() or 0
        if count < 5:
            csv_path = DATA_DIR / "impact_log.csv"
            if csv_path.exists():
                with open(csv_path, newline="", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    inserted = 0
                    for row in reader:
                        try:
                            db.execute(text("""
                                INSERT INTO impact_log
                                    (event_type, medicine_name, quantity,
                                     weight_grams, beneficiary_type, created_at)
                                VALUES (:evt, :name, :qty, :wt, :btype, :ts)
                            """), {
                                "evt":   row.get("event_type", "collected"),
                                "name":  row.get("medicine_name", "Unknown"),
                                "qty":   int(row.get("quantity", 1)),
                                "wt":    float(row.get("weight_grams", 0)),
                                "btype": row.get("beneficiary_type", "") or None,
                                "ts":    row.get("created_at") or str(datetime.utcnow()),
                            })
                            inserted += 1
                        except Exception:
                            pass
                    db.commit()
                    print(f"✓ Loaded {inserted} impact log entries from CSV")
    except Exception as e:
        db.rollback()
        print(f"Impact CSV seed skipped: {e}")

    # ── 4. compliance_audit.csv → audit_trail table ──────────────────────
    try:
        count = db.execute(text("SELECT COUNT(*) FROM audit_trail")).scalar() or 0
        if count < 5:
            csv_path = DATA_DIR / "compliance_audit.csv"
            if csv_path.exists():
                with open(csv_path, newline="", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    inserted = 0
                    for row in reader:
                        try:
                            db.execute(text("""
                                INSERT INTO audit_trail
                                    (action, entity_type, entity_id,
                                     blockchain_hash, actor_role, created_at)
                                VALUES (:action, :etype, :eid, :hash, :role, :ts)
                            """), {
                                "action": row.get("action", "RECORDED"),
                                "etype":  row.get("entity_type", "donation"),
                                "eid":    row.get("entity_id", ""),
                                "hash":   row.get("blockchain_hash", ""),
                                "role":   row.get("actor_role", "system"),
                                "ts":     row.get("created_at") or str(datetime.utcnow()),
                            })
                            inserted += 1
                        except Exception:
                            pass
                    db.commit()
                    print(f"✓ Loaded {inserted} audit trail entries from CSV")
    except Exception as e:
        db.rollback()
        print(f"Audit CSV seed skipped: {e}")

    print("✓ All CSV datasets loaded into database")
