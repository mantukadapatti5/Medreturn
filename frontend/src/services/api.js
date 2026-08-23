import axios from "axios";

const API_BASE =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});


// ============================================================
// AUTHORIZATION
// ============================================================

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("medreturn_token");

    if (token) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);


// ============================================================
// AUTH
// ============================================================

export const register = (data) =>
  api.post("/api/auth/register", data);

export const login = (data) =>
  api.post("/api/auth/login", data);


// ============================================================
// DONATIONS
// ============================================================

export const createDonation = (data) =>
  api.post("/api/donations", data);

export const getMyDonations = () =>
  api.get("/api/donations/my");

export const getPendingPickups = () =>
  api.get("/api/donations/pending-pickups");

export const assignPickup = (id) =>
  api.patch(`/api/donations/${id}/assign`);

export const collectPickup = (id) =>
  api.patch(`/api/donations/${id}/collect`);


// ============================================================
// SORTING
// ============================================================

export const getSortingQueue = () =>
  api.get("/api/sorting/queue");

export const classifyDonation = (data) =>
  api.post("/api/sorting/classify", data);

export const getReinspectionQueue = () =>
  api.get("/api/redistribution/reinspection-queue");

export const startReinspection = (batchId) =>
  api.patch(
    `/api/redistribution/${batchId}/start-reinspection`
  );

export const reinspectMedicine = (data) =>
  api.post("/api/sorting/reverify", data);


// ============================================================
// REDISTRIBUTION
// ============================================================

export const getAvailableMeds = () =>
  api.get("/api/redistribution/available");

export const requestBatch = (data) =>
  api.post("/api/redistribution/request", data);

/*
 * NGO endpoint.
 *
 * Returns only requests belonging to the authenticated NGO.
 */
export const getMyRedistributionRequests = () =>
  api.get("/api/redistribution/my-requests");

export const getRedistributionRequests = () =>
  api.get("/api/redistribution/requests");

export const confirmHandover = (id) =>
  api.patch(
    `/api/redistribution/${id}/confirm-handover`
  );


// ============================================================
// DISPOSAL
// ============================================================

export const getDisposalQueue = () =>
  api.get("/api/disposal/queue");

export const confirmDisposal = (data) =>
  api.post("/api/disposal/confirm", data);


// ============================================================
// IMPACT
// ============================================================

export const getImpactSummary = () =>
  api.get("/api/impact/summary");

export const getRecentActivity = () =>
  api.get("/api/impact/recent-activity");

export const getLiveCounts = () =>
  api.get("/api/impact/live-counts");

export const getTransactionHistory = (limit = 50) =>
  api.get(`/api/impact/transactions?limit=${limit}`);


// ============================================================
// COMPLIANCE
// ============================================================

export const getComplianceReport = () =>
  api.get("/api/compliance/report");


export default api;