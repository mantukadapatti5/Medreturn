import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useEffect, useState } from "react";
import { getLiveCounts } from "../services/api";

const NAV_BY_ROLE = {
  citizen: [
    { label: "🏠 Dashboard",         path: "/citizen/dashboard" },
    { label: "💊 Donate Medicines",  path: "/citizen/donate" },
  ],
  agent: [
    { label: "🗺️ Pickup Map",       path: "/agent/dashboard" },
  ],
  sorter: [
    { label: "🔬 Sorting Queue",     path: "/sorter/dashboard" },
    { label: "🔁 NGO Requests",      path: "/sorter/requests" },
    { label: "♻️ Disposal Queue",    path: "/sorter/disposal" },
  ],
  ngo: [
    { label: "🏥 Medicine Marketplace", path: "/ngo/dashboard" },
  ],
  admin: [
    { label: "📊 Impact Dashboard",  path: "/admin/dashboard" },
    { label: "🧾 Transaction History", path: "/admin/transactions" },
  ],
};

const ROLE_COLORS = {
  citizen: "teal",
  agent:   "sky",
  sorter:  "purple",
  ngo:     "emerald",
  admin:   "orange",
};

const PortalLayout = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const navItems = NAV_BY_ROLE[user?.role] || [];
  const color = ROLE_COLORS[user?.role] || "slate";

  // Live counts in sidebar — gives the portal a sense of life
  const [counts, setCounts] = useState(null);
  useEffect(() => {
    const fetch = () => getLiveCounts().then(r => setCounts(r.data)).catch(() => {});
    fetch();
    const interval = setInterval(fetch, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleLogout = () => { logout(); navigate("/login"); };

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 border-r border-slate-200 bg-white flex-col hidden md:flex">
        {/* Brand */}
        <div className="px-6 py-6 border-b border-slate-100">
          <p className="text-xs font-bold uppercase tracking-widest text-slate-400">MedReturn</p>
          <p className={`text-xl font-bold text-${color}-600 capitalize mt-0.5`}>
            {user?.role} Portal
          </p>
          <p className="text-xs text-slate-400 mt-0.5 truncate">{user?.name}</p>
        </div>

        {/* Live system counts in sidebar */}
        {counts && (
          <div className="px-4 py-3 border-b border-slate-100 space-y-1">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">System Live</p>
            {[
              { label: "Pending Pickups",   value: counts.pending_pickups,         icon: "🚚" },
              { label: "In Sorting",        value: counts.collected_awaiting_sort,  icon: "🔬" },
              { label: "For NGOs",          value: counts.available_for_ngo,        icon: "🏥" },
              { label: "For Disposal",      value: counts.awaiting_disposal,        icon: "♻️" },
            ].map((c) => (
              <div key={c.label} className="flex items-center justify-between px-2 py-1 rounded-lg hover:bg-slate-50">
                <span className="text-xs text-slate-500">{c.icon} {c.label}</span>
                <span className={`text-xs font-bold ${c.value > 0 ? `text-${color}-600` : "text-slate-300"}`}>
                  {c.value}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Nav */}
        <nav className="flex-1 px-4 py-4 space-y-1">
          {navItems.map((item) => (
            <NavLink key={item.path} to={item.path}
              className={({ isActive }) =>
                `block rounded-xl px-4 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? `bg-${color}-50 text-${color}-700 font-semibold`
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }>
              {item.label}
            </NavLink>
          ))}
        </nav>

        {/* Logout */}
        <div className="px-4 py-4 border-t border-slate-100">
          <button onClick={handleLogout}
            className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-500 hover:bg-red-50 hover:text-red-600 hover:border-red-200 transition-colors">
            ← Logout
          </button>
        </div>
      </aside>

      {/* Mobile top bar */}
      <div className="md:hidden fixed top-0 left-0 right-0 z-50 bg-white border-b border-slate-200 px-4 py-3 flex items-center justify-between">
        <p className={`font-bold text-${color}-600 capitalize`}>{user?.role} Portal</p>
        <button onClick={handleLogout} className="text-xs text-slate-500 border border-slate-200 rounded-lg px-3 py-1.5">
          Logout
        </button>
      </div>

      {/* Main content */}
      <main className="flex-1 p-4 md:p-10 max-w-5xl mx-auto w-full mt-14 md:mt-0">
        <Outlet />
      </main>
    </div>
  );
};

export default PortalLayout;
