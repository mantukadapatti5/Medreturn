"""Seeds demo users for all 5 roles so you can log in immediately."""
from sqlalchemy.orm import Session
from .services.security import get_password_hash
from .models.user import User

DEMO_USERS = [
    {"name": "Lakshmi Citizen", "email": "citizen@medreturn.com", "password": "citizen@12",
     "role": "citizen", "phone": "9876543210", "address": "MG Road, Mysuru", "pincode": "570001"},
    {"name": "Ravi Agent", "email": "agent@medreturn.com", "password": "agent@12",
     "role": "agent", "phone": "9876543211", "current_lat": 12.2958, "current_lng": 76.6394},
    {"name": "Priya Sorter", "email": "sorter@medreturn.com", "password": "sorter@12",
     "role": "sorter", "phone": "9876543212"},
    {"name": "Hope Foundation NGO", "email": "ngo@medreturn.com", "password": "ngo@12",
     "role": "ngo", "phone": "9876543213", "ngo_type": "ngo"},
    {"name": "System Admin", "email": "admin@medreturn.com", "password": "admin@12",
     "role": "admin", "phone": "9876543214"},
]


def run_seed(db: Session) -> None:
    for u in DEMO_USERS:
        existing = db.query(User).filter(User.email == u["email"]).first()
        if existing:
            continue
        user = User(
            name=u["name"], email=u["email"],
            password=get_password_hash(u["password"]),
            role=u["role"], phone=u.get("phone"),
            address=u.get("address"), pincode=u.get("pincode"),
            current_lat=u.get("current_lat"), current_lng=u.get("current_lng"),
            ngo_type=u.get("ngo_type"), verified=True,
        )
        db.add(user)
    db.commit()
    print("Seeded 5 demo users (citizen/agent/sorter/ngo/admin @medreturn.com)")
