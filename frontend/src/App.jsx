import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./components/ToastProvider";
import ProtectedRoute from "./components/ProtectedRoute";
import PortalLayout from "./components/PortalLayout";

import LoginPage    from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";

import CitizenDashboard from "./pages/citizen/CitizenDashboard";
import DonateMedicines  from "./pages/citizen/DonateMedicines";

import PickupMap from "./pages/agent/PickupMap";

import SorterDashboard    from "./pages/sorter/SorterDashboard";
import DisposalQueue      from "./pages/sorter/DisposalQueue";
import ReverificationQueue from "./pages/sorter/ReverificationQueue";

import NGOMarketplace from "./pages/ngo/NGOMarketplace";

import ImpactDashboard    from "./pages/admin/ImpactDashboard";
import TransactionHistory from "./pages/admin/TransactionHistory";

function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            {/* Public routes */}
            <Route path="/login"    element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Citizen Portal */}
            <Route path="/citizen" element={
              <ProtectedRoute role="citizen"><PortalLayout /></ProtectedRoute>
            }>
              <Route path="dashboard" element={<CitizenDashboard />} />
              <Route path="donate"    element={<DonateMedicines />} />
              <Route index element={<Navigate to="dashboard" replace />} />
            </Route>

            {/* Agent Portal */}
            <Route path="/agent" element={
              <ProtectedRoute role="agent"><PortalLayout /></ProtectedRoute>
            }>
              <Route path="dashboard" element={<PickupMap />} />
              <Route index element={<Navigate to="dashboard" replace />} />
            </Route>

            {/* Sorter Portal */}
            <Route path="/sorter" element={
              <ProtectedRoute role="sorter"><PortalLayout /></ProtectedRoute>
            }>
              <Route path="dashboard" element={<SorterDashboard />} />
              <Route path="requests"  element={<ReverificationQueue />} />
              <Route path="disposal"  element={<DisposalQueue />} />
              <Route index element={<Navigate to="dashboard" replace />} />
            </Route>

            {/* NGO Portal */}
            <Route path="/ngo" element={
              <ProtectedRoute role="ngo"><PortalLayout /></ProtectedRoute>
            }>
              <Route path="dashboard" element={<NGOMarketplace />} />
              <Route index element={<Navigate to="dashboard" replace />} />
            </Route>

            {/* Admin Portal */}
            <Route path="/admin" element={
              <ProtectedRoute role="admin"><PortalLayout /></ProtectedRoute>
            }>
              <Route path="dashboard" element={<ImpactDashboard />} />
              <Route path="transactions" element={<TransactionHistory />} />
              <Route index element={<Navigate to="dashboard" replace />} />
            </Route>

            {/* Default */}
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

export default App;
