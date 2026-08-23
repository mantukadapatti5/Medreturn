from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .database import engine, Base, SessionLocal
from .models import user, donation, medicine_batch, impact_log, audit_trail  # noqa: F401 - registers tables
from .seed import run_seed

from .routes.auth import router as auth_router
from .routes.donations import router as donations_router
from .routes.sorting import router as sorting_router
from .routes.redistribution import router as redistribution_router
from .routes.disposal import router as disposal_router
from .routes.impact import router as impact_router
from .routes.compliance import router as compliance_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    # Extra tables not in SQLAlchemy models yet (raw SQL, simple and safe)
    db = SessionLocal()
    try:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS impact_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT, medicine_name TEXT, quantity INTEGER DEFAULT 0,
                weight_grams REAL DEFAULT 0, beneficiary_type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS audit_trail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT, entity_type TEXT, entity_id TEXT,
                blockchain_hash TEXT, actor_role TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        db.commit()
        run_seed(db)
        from .seed_from_csv import seed_from_csv  # ← CSV datasets
        seed_from_csv(db)                         # ← loads 100 donations, 80 batches, 150 events
    finally:
        db.close()

    yield


app = FastAPI(
    title="MedReturn API",
    description="Medicine recycling and redistribution platform backend.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api")
app.include_router(donations_router, prefix="/api")
app.include_router(sorting_router, prefix="/api")
app.include_router(redistribution_router, prefix="/api")
app.include_router(disposal_router, prefix="/api")
app.include_router(impact_router, prefix="/api")
app.include_router(compliance_router, prefix="/api")


@app.get("/")
def root():
    return {"message": "MedReturn backend is running", "version": "0.1.0"}


@app.get("/health")
def health():
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        db_status = "connected"
    except Exception:
        db_status = "unreachable"
    return {"status": "healthy", "database": db_status}
