import { useAuth } from "../../context/AuthContext";
import { getMyDonations } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";

const STATUS_CONFIG = {
  PENDING_PICKUP: { cls: "bg-amber-100 text-amber-700 border-amber-200",       label: "⏳ Awaiting Pickup",   step: 0 },
  ASSIGNED:       { cls: "bg-sky-100 text-sky-700 border-sky-200",             label: "🚗 Agent On the Way",  step: 1 },
  COLLECTED:      { cls: "bg-blue-100 text-blue-700 border-blue-200",          label: "📦 Collected",          step: 2 },
  SORTED:         { cls: "bg-purple-100 text-purple-700 border-purple-200",    label: "🔬 Being Sorted",       step: 3 },
  REDISTRIBUTED:  { cls: "bg-emerald-100 text-emerald-700 border-emerald-200", label: "🎁 Helped Someone",     step: 4 },
  DISPOSED:       { cls: "bg-slate-200 text-slate-600 border-slate-300",       label: "♻️ Safely Disposed",   step: 4 },
};

const STEP_LABELS = ["Submitted", "Picked Up", "Collected", "Sorted", "Done"];

const ProgressBar = ({ status }) => {
  const step = STATUS_CONFIG[status]?.step ?? 0;
  return (
    <div className="mt-3">
      <div className="flex items-center gap-0">
        {STEP_LABELS.map((label, i) => (
          <div key={label} className="flex items-center flex-1">
            <div className="flex flex-col items-center">
              <div className={`w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-all ${
                i <= step
                  ? "bg-teal-500 border-teal-500 text-white"
                  : "bg-white border-slate-300 text-slate-400"
              }`}>
                {i <= step ? "✓" : i + 1}
              </div>
              <span className={`text-[9px] mt-0.5 whitespace-nowrap ${
                i <= step ? "text-teal-600 font-medium" : "text-slate-400"
              }`}>
                {label}
              </span>
            </div>
            {i < STEP_LABELS.length - 1 && (
              <div className={`flex-1 h-0.5 mb-3 transition-all ${i < step ? "bg-teal-400" : "bg-slate-200"}`} />
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

const DEMO_DONATIONS = [
  { id: 1001, medicine_name: "Amoxicillin 250mg",  quantity: 12, status: "REDISTRIBUTED",  qr_code: "MED-DEMO0001", created_at: new Date(Date.now() - 3 * 86400000).toISOString() },
  { id: 1002, medicine_name: "Paracetamol 500mg",  quantity: 30, status: "COLLECTED",       qr_code: "MED-DEMO0002", created_at: new Date(Date.now() - 86400000).toISOString() },
  { id: 1003, medicine_name: "Vitamin D3 Tablets", quantity: 60, status: "PENDING_PICKUP",  qr_code: "MED-DEMO0003", created_at: new Date().toISOString() },
];

const CitizenDashboard = () => {
  const { user } = useAuth();

  const { data, loading, pulse, lastUpdated } = useLivePolling(
    async () => {
      try {
        return (await getMyDonations()).data;
      } catch {
        return { donations: DEMO_DONATIONS };
      }
    },
    { intervalMs: 10000 }
  );

  const donations = data?.donations?.length > 0 ? data.donations : DEMO_DONATIONS;

  const stats = {
    total:      donations.length,
    pending:    donations.filter((d) => d.status === "PENDING_PICKUP").length,
    inProgress: donations.filter((d) => ["ASSIGNED", "COLLECTED", "SORTED"].includes(d.status)).length,
    completed:  donations.filter((d) => ["REDISTRIBUTED", "DISPOSED"].includes(d.status)).length,
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Welcome, {user?.name}! 👋</h1>
          <p className="mt-1 text-slate-500">Track your medicine donations — see their real-world journey.</p>
        </div>
        <LiveBadge pulse={pulse} lastUpdated={lastUpdated} label="Auto-updating" />
      </div>

      <div className="grid gap-3 grid-cols-2 md:grid-cols-4">
        {[
          { label: "Total Donated",   value: stats.total,       color: "teal",    icon: "💊" },
          { label: "Awaiting Pickup", value: stats.pending,     color: "amber",   icon: "⏳" },
          { label: "In Progress",     value: stats.inProgress,  color: "sky",     icon: "🔄" },
          { label: "Helped Someone",  value: stats.completed,   color: "emerald", icon: "❤️" },
        ].map((s) => (
          <div key={s.label}
            className={`rounded-2xl border p-4 text-center bg-${s.color}-50 border-${s.color}-200 transition-all duration-300 ${pulse ? "shadow-md" : "shadow-sm"}`}>
            <p className="text-2xl">{s.icon}</p>
            <p className={`text-3xl font-bold mt-1 text-${s.color}-800`}>{s.value}</p>
            <p className={`text-xs font-semibold uppercase tracking-widest text-${s.color}-600 mt-1`}>{s.label}</p>
          </div>
        ))}
      </div>

      {stats.completed > 0 && (
        <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 flex items-center gap-3">
          <span className="text-3xl">🌟</span>
          <div>
            <p className="font-bold text-emerald-800">
              Your donations helped {stats.completed} {stats.completed === 1 ? "person" : "people"}!
            </p>
            <p className="text-sm text-emerald-700 mt-0.5">
              Estimated ₹{(stats.completed * 450).toLocaleString("en-IN")} worth of medicines redistributed through your kindness.
            </p>
          </div>
        </div>
      )}

      <a href="/citizen/donate"
        className="flex items-center justify-center gap-2 rounded-2xl bg-teal-600 text-white py-4 font-bold text-lg hover:bg-teal-700 transition-all hover:shadow-lg">
        <span className="text-2xl">+</span> Donate Unused Medicines
      </a>

      <div className="rounded-3xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100 flex justify-between items-center">
          <h2 className="text-lg font-semibold text-slate-800">My Donation History</h2>
          <span className="text-xs text-slate-400">{donations.length} total</span>
        </div>

        {loading && donations.length === 0 ? (
          <p className="p-10 text-center text-slate-400 animate-pulse">Loading your donations...</p>
        ) : donations.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-4xl mb-3">💊</p>
            <p className="text-slate-500 font-medium">No donations yet.</p>
            <p className="text-sm text-slate-400 mt-1">Click above to donate your first medicine!</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {donations.map((d) => {
              const cfg = STATUS_CONFIG[d.status] || STATUS_CONFIG.PENDING_PICKUP;
              return (
                <div key={d.id} className={`p-5 transition-colors duration-500 ${pulse ? "bg-teal-50/20" : ""}`}>
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <p className="font-bold text-slate-900 text-base">{d.medicine_name}</p>
                      <p className="text-sm text-slate-500 mt-0.5">
                        Qty: <span className="font-medium text-slate-700">{d.quantity}</span>
                        <span className="mx-2">·</span>
                        QR: <span className="font-mono text-xs text-teal-600">{d.qr_code}</span>
                      </p>
                      <ProgressBar status={d.status} />
                    </div>
                    <div className="shrink-0 text-right">
                      <span className={`rounded-full px-3 py-1 text-xs font-bold border ${cfg.cls}`}>
                        {cfg.label}
                      </span>
                      <p className="text-xs text-slate-400 mt-1.5">
                        {new Date(d.created_at).toLocaleDateString("en-IN", {
                          day: "numeric", month: "short", year: "numeric"
                        })}
                      </p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default CitizenDashboard;
