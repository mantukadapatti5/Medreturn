# MedReturn — Medicine Recycling & Redistribution Platform

"Medicines don't expire in our system — they reach someone who needs them."

A full-stack platform connecting citizens with unused/expired medicines to pickup
agents, sorting centers, NGOs, and disposal facilities — preventing waste and
helping underserved patients.

---

## What's Built (Modules A-E mapped to code)

| Module | Name | Backend Route | Frontend Page |
|---|---|---|---|
| M1 | Auth + RBAC (5 roles) | routes/auth.py | LoginPage.jsx, RegisterPage.jsx |
| M2 (Module A) | Citizen Donation Portal | routes/donations.py | DonateMedicines.jsx, CitizenDashboard.jsx |
| M3 (Module B) | Agent GPS Pickup | routes/donations.py (pickup endpoints) | PickupMap.jsx |
| M4 (Module C) | ML Medicine Classifier | ml/expiry_classifier.py, routes/sorting.py | SorterDashboard.jsx |
| M5 | Inventory (medicine batches) | models/medicine_batch.py | (used across sorter/ngo/admin) |
| M6 (Module D) | NGO Redistribution Marketplace | routes/redistribution.py | NGOMarketplace.jsx |
| M7 (Module E) | Disposal Tracking + Blockchain TX | routes/disposal.py | DisposalQueue.jsx |
| M8 | Impact Dashboard | routes/impact.py | ImpactDashboard.jsx |
| M9 | Compliance + PDF Reports | routes/compliance.py | (PDF download endpoint ready) |
| M10 | Notifications | Not yet built — see "Next Steps" below |

---

## Application Flow (end to end)

1. **Citizen** registers → fills donation form (medicine name, qty, expiry, address) → gets QR code
2. **Agent** sees pending pickups on a live map → assigns to self → visits home → marks "Collected"
3. **Sorter** sees collected medicines in queue → checks packaging → clicks classify → ML model returns valid/expired with confidence score
4. Valid medicines → appear in **NGO Marketplace** → NGO requests → sorter confirms handover → blockchain TX created → impact logged
5. Expired medicines → appear in **Disposal Queue** → sorter selects licensed facility → confirms disposal → blockchain TX created → impact logged
6. **Admin** sees live Impact Dashboard — units collected/redistributed/disposed, value saved, recent activity feed

---

## Tech Stack

- **Frontend:** React 18, Vite, Tailwind CSS, React Router v6, React-Leaflet (maps), Axios
- **Backend:** FastAPI, SQLAlchemy, Pydantic, JWT auth (python-jose), bcrypt (passlib)
- **ML:** scikit-learn RandomForest (expiry/condition classifier — see ml/expiry_classifier.py for upgrade path to CNN)
- **Database:** SQLite (dev) — swap DATABASE_URL in config.py for PostgreSQL in production
- **PDF Reports:** ReportLab

---

## How to Run

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Backend runs at http://localhost:8000
API docs at http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at http://localhost:3000

---

## Demo Login Accounts (auto-seeded on first backend run)

| Role | Email | Password |
|---|---|---|
| Citizen | citizen@medreturn.com | citizen@12 |
| Agent | agent@medreturn.com | agent@12 |
| Sorter | sorter@medreturn.com | sorter@12 |
| NGO | ngo@medreturn.com | ngo@12 |
| Admin | admin@medreturn.com | admin@12 |

---

## Demo Flow to Show Judges/Interviewers

1. Login as **citizen** → Donate Medicines → fill form → see QR code generated
2. Login as **agent** → Pickup Map → see the pin → click "Collected"
3. Login as **sorter** → Sorting Queue → classify the medicine (valid/expired)
4. If valid: Login as **ngo** → Marketplace → request the batch
5. Back to **sorter** → confirm handover (this creates the blockchain TX)
6. Login as **admin** → Impact Dashboard → see live updated numbers

This shows the COMPLETE lifecycle in under 5 minutes — very demo-friendly.

---

## Next Steps to Extend (Module-by-module roadmap)

1. **M10 Notifications** — add Twilio SMS or smtplib email when:
   - Agent is assigned (notify citizen)
   - Medicine redistributed (notify NGO)
2. **Real Google Maps routing** — currently uses OpenStreetMap via Leaflet (free, no API key needed). Add `google_maps_api_key` in config.py for turn-by-turn directions.
3. **CNN photo classifier** — once you have ~200 photos of medicine packaging, upgrade `ml/expiry_classifier.py` per the note at the bottom of that file.
4. **Blockchain — real Hyperledger Fabric** — currently mock (in-memory). Same pattern as your SIH project's fabric_client.py.
5. **PostgreSQL for production** — change `database_url` in `config.py`.
6. **Deploy** — Railway/Render for backend, Vercel/Netlify for frontend (both have free tiers).

---

## Project Folder Structure

```
medreturn/
├── backend/
│   ├── main.py                    # FastAPI app, lifespan, router registration
│   ├── config.py                  # Settings, paths
│   ├── database.py                # SQLAlchemy engine/session
│   ├── seed.py                    # Demo user seeding
│   ├── requirements.txt
│   ├── models/
│   │   ├── user.py                 # All 5 roles in one table
│   │   ├── donation.py             # M2
│   │   ├── medicine_batch.py       # M4/M5/M6/M7
│   │   ├── impact_log.py           # M8
│   │   └── audit_trail.py          # M9
│   ├── routes/
│   │   ├── auth.py                 # M1
│   │   ├── donations.py            # M2/M3
│   │   ├── sorting.py              # M4
│   │   ├── redistribution.py       # M6
│   │   ├── disposal.py             # M7
│   │   ├── impact.py               # M8
│   │   └── compliance.py           # M9
│   ├── ml/
│   │   └── expiry_classifier.py    # M4 ML model
│   └── services/
│       └── security.py             # JWT, password hashing, RBAC
└── frontend/
    ├── src/
    │   ├── App.jsx                  # All routes
    │   ├── main.jsx
    │   ├── index.css
    │   ├── context/
    │   │   └── AuthContext.jsx
    │   ├── components/
    │   │   ├── ProtectedRoute.jsx
    │   │   └── PortalLayout.jsx
    │   ├── services/
    │   │   └── api.js               # All API calls
    │   └── pages/
    │       ├── auth/
    │       │   ├── LoginPage.jsx
    │       │   └── RegisterPage.jsx
    │       ├── citizen/             # Module A
    │       │   ├── CitizenDashboard.jsx
    │       │   └── DonateMedicines.jsx
    │       ├── agent/                # Module B
    │       │   └── PickupMap.jsx
    │       ├── sorter/               # Module C
    │       │   ├── SorterDashboard.jsx
    │       │   └── DisposalQueue.jsx # Module E
    │       ├── ngo/                  # Module D
    │       │   └── NGOMarketplace.jsx
    │       └── admin/
    │           └── ImpactDashboard.jsx
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── index.html
```
