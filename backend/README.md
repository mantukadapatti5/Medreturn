# MedReturn — Live Interactive Frontend Upgrade

## What this zip contains

This is the UPGRADED live-interactive version of the MedReturn frontend.
Copy these files OVER your existing medreturn project from the previous zip.

### New files added / replaced:

| File | What changed |
|---|---|
| src/hooks/useLivePolling.js | NEW — shared polling hook used by all 5 portals |
| src/components/LiveBadge.jsx | NEW — pulsing green live indicator shown on every page |
| src/components/ToastProvider.jsx | NEW — toast notification system (top-right popups) |
| src/components/PortalLayout.jsx | UPGRADED — live sidebar counts, mobile top bar |
| src/components/ProtectedRoute.jsx | UPGRADED — loading spinner instead of blank |
| src/context/AuthContext.jsx | same as before |
| src/services/api.js | UPGRADED — added getLiveCounts() |
| src/App.jsx | UPGRADED — ToastProvider wraps all routes |
| src/index.css | UPGRADED — slideIn animation, leaflet fix |
| src/main.jsx | same as before |
| src/pages/auth/LoginPage.jsx | UPGRADED — one-click demo account buttons |
| src/pages/auth/RegisterPage.jsx | UPGRADED — visual role selector with cards |
| src/pages/citizen/CitizenDashboard.jsx | UPGRADED — live polling, progress tracker bar |
| src/pages/citizen/DonateMedicines.jsx | UPGRADED — autocomplete, expired warning, animation |
| src/pages/agent/PickupMap.jsx | UPGRADED — toast on collect, loading skeleton, MapCenter |
| src/pages/sorter/SorterDashboard.jsx | UPGRADED — session stats, live queue, toast on classify |
| src/pages/sorter/DisposalQueue.jsx | UPGRADED — live polling, per-facility loading states |
| src/pages/ngo/NGOMarketplace.jsx | UPGRADED — optimistic updates, batch summary strip |
| src/pages/admin/ImpactDashboard.jsx | UPGRADED — count-up animation, live activity highlight |
| backend/routes/impact.py | UPGRADED — added /api/impact/live-counts endpoint |

---

## How to use this upgrade

### Step 1 — Copy frontend files
Copy everything from `frontend/src/` into your existing project's `frontend/src/` folder.
This will overwrite the old pages and add the new hooks/components.

### Step 2 — Copy backend file
Copy `backend/routes/impact.py` into your existing project's `backend/routes/impact.py`.
This adds the `/api/impact/live-counts` endpoint used by all portal sidebars.

### Step 3 — Run the project
```bash
# Terminal 1 — Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

---

## What "live interactive" means in this version

### Every page now:
- Auto-polls the backend every 6-10 seconds silently (no spinner, no flicker)
- Shows a pulsing green dot with last-updated timestamp in the top-right
- The dot briefly pulses when new data arrives

### Toast notifications (top-right popups):
- ✅ Green — success actions (collected, classified, disposed, requested)
- ❌ Red — error messages
- ⚡ Purple — new live activity detected
- ℹ️ Blue — informational messages

### Per-page live upgrades:

**Login page:**
- Click any demo account row to auto-fill email + password
- One click → login instantly

**Register page:**
- 4 visual role cards with icons and descriptions
- Click a card to select your role — much clearer than a dropdown

**Citizen Dashboard:**
- Status progress tracker bar on each donation (4 dots showing journey)
- Auto-refreshes every 10s — if agent collects, status updates automatically
- Stats cards: Total / Awaiting / In Progress / Helped Someone

**Citizen Donate form:**
- Autocomplete dropdown for common medicine names (type to filter)
- Shows "⚠️ Expired — still accepted" warning if expiry date is in the past
- Animated ✅ success screen with bounce animation

**Agent Pickup Map:**
- OpenStreetMap with pins for every pending pickup
- Map re-centers automatically when pickup list changes
- Click pin → popup with Assign + Collected buttons
- Loading skeleton while map initialises
- List below map with same actions

**Sorter Dashboard:**
- Session stats: classified today / valid / expired counters
- ML classify button shows "🔬 Analyzing..." spinner while waiting
- Result card color-coded: green for valid, red for expired
- Auto-refreshes queue every 8s

**Disposal Queue:**
- Per-facility loading states (each button shows ⏳ independently)
- Blockchain TX ID shown after successful disposal
- Auto-refreshes every 10s

**NGO Marketplace:**
- Optimistic UI: button changes to "✅ Requested" immediately (no waiting for server)
- Summary strip showing total batches and total units
- Auto-refreshes every 8s — new batches from sorter appear automatically

**Admin Impact Dashboard:**
- Count-up animation — numbers roll up when they change
- Pipeline strip showing live: Pending Pickups / In Sorting / Total Donations / Active Today
- Stat cards scale slightly when data refreshes (pulse effect)
- Activity feed row highlights purple briefly when new event arrives

**Sidebar (all portals):**
- Live system counts update every 10s: Pending Pickups / In Sorting / For NGOs / For Disposal
- Shows real numbers in teal if > 0, grey if 0
- Mobile: collapsed top bar with role name + logout

---

## Demo flow — show all 5 portals in 5 minutes

Open 5 browser tabs and follow this sequence:

1. Tab 1: Login as **citizen** → Donate Medicines → fill form → submit
   → See QR code appear → Green success screen

2. Tab 2: Login as **agent** → Pickup Map → see the pin on map
   → Click "Collected" → toast fires → donation disappears from map

3. Tab 3: Login as **sorter** → Sorting Queue → see the medicine
   → Click "Intact Packaging → Classify" → ML result appears in 1 second
   → Either "✅ VALID" or "🗑️ EXPIRED" with confidence %

4. If valid → Tab 4: Login as **ngo** → Marketplace → see the batch
   → Click "Request This Batch" → button turns "✅ Requested" instantly

5. Tab 5: Login as **admin** → Impact Dashboard
   → Numbers animate up → Activity feed shows "Redistributed to NGO"

Total demo time: under 5 minutes. Every action is visible across tabs.
This is what interviewers want to see — a real working system, not mockups.
