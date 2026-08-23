# MedReturn — Deep Verification & Fixes (this build)

Three uploaded ZIPs were compared. `medreturn_2` was the most advanced,
self-consistent base (backend + frontend already matched, including the
live-interactive UI). It was used as the single source; the other two
zips were older, already-superseded snapshots.

## Bugs found and fixed

1. **Critical — NGO → sorter handover was a dead end.**
   NGO "Request Batch" correctly moved a batch to `REVERIFICATION_PENDING`,
   but no page in the app let a sorter see or act on that queue, so
   `confirm-handover` was never reachable and the batch never actually
   redistributed. Added a new Sorter page/nav item, **🔁 NGO Requests**
   (`frontend/src/pages/sorter/ReverificationQueue.jsx`), that lists
   pending requests and re-verifies + hands them over.

2. **Critical — expired medicines could never reach the disposal queue.**
   `backend/routes/sorting.py` set a freshly classified expired/failed
   batch's status to `"DISPOSAL"`, but `backend/routes/disposal.py`'s
   queue only ever looks for `status == "IN_STOCK"`. Fixed both
   assignment points in `sorting.py` (`classify()` and `reverify()`)
   to use `IN_STOCK`, matching `disposal.py`'s documented contract.

3. `frontend/src/services/api.js` — `reinspectMedicine` posted to
   `/api/sorting/reinspect`, which doesn't exist. Fixed to
   `/api/sorting/reverify`.

4. `frontend/src/pages/sorter/DisposalQueue.jsx` — read
   `data.licensed_facilities` (backend sends `facilities`), and
   `done.blockchain_tx_id` (backend sends `transaction_reference`).
   Both fixed.

## New feature (as requested)

- **Admin → 🧾 Transaction History**: new nav item + page, backed by a
  new endpoint `GET /api/impact/transactions` (admin-only) that merges
  `audit_trail` and `impact_log` into one live, chronological feed of
  every action across all 5 portals.

## Verified end-to-end (live, against a running instance)

- All 5 demo logins (citizen/agent/sorter/ngo/admin).
- Donate → assign → collect → classify → **NGO request → re-verify →
  handover → REDISTRIBUTED**, with a real transaction reference.
- Donate → collect → classify(expired) → **disposal queue → confirm
  disposal → DISPOSED**, with a real transaction reference.
- Both flows appear correctly and immediately in the new admin
  Transaction History feed.
- `npm run build` — clean, 147 modules, no errors.

## Honest scope note

This is demo/hackathon-grade, not production-hardened: the disposal
facility list and "blockchain" transaction references are
application-generated config/IDs, not a real ledger or verified
external licensing (this is stated in the backend's own docstrings).
That's appropriate for an SIH demo; flagging it so it isn't mistaken
for a production compliance claim.
