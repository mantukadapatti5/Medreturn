from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from typing import Optional

from ..database import get_db
from ..models.user import User
from ..services.security import (
    get_password_hash,
    authenticate_user,
    create_access_token,
    get_user_by_email,
)

router = APIRouter(prefix="/auth", tags=["Auth"])

VALID_ROLES = {"citizen", "agent", "sorter", "ngo", "admin"}


class RegisterPayload(BaseModel):
    name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None
    role: str  # citizen | agent | sorter | ngo | admin
    address: Optional[str] = None
    pincode: Optional[str] = None
    ngo_type: Optional[str] = None  # only for role=ngo


class LoginPayload(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    name: str
    role: str
    redirect_to: str
    expires_at: str


ROLE_REDIRECTS = {
    "citizen": "/citizen/dashboard",
    "agent":   "/agent/dashboard",
    "sorter":  "/sorter/dashboard",
    "ngo":     "/ngo/dashboard",
    "admin":   "/admin/dashboard",
}


@router.post("/register", response_model=AuthResponse)
def register(payload: RegisterPayload, db: Session = Depends(get_db)):
    role = payload.role.lower().strip()
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Role must be one of {VALID_ROLES}")

    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered.")

    user = User(
        name=payload.name,
        email=payload.email.lower().strip(),
        password=get_password_hash(payload.password),
        phone=payload.phone,
        role=role,
        address=payload.address,
        pincode=payload.pincode,
        ngo_type=payload.ngo_type if role == "ngo" else None,
        verified=True if role in {"citizen", "ngo"} else False,  # agents/sorters need admin approval
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, expires_at = create_access_token({"sub": str(user.id), "role": user.role})
    return AuthResponse(
        access_token=token,
        user_id=user.id,
        name=user.name,
        role=user.role,
        redirect_to=ROLE_REDIRECTS.get(user.role, "/"),
        expires_at=expires_at,
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginPayload, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token, expires_at = create_access_token({"sub": str(user.id), "role": user.role})
    return AuthResponse(
        access_token=token,
        user_id=user.id,
        name=user.name,
        role=user.role,
        redirect_to=ROLE_REDIRECTS.get(user.role, "/"),
        expires_at=expires_at,
    )
