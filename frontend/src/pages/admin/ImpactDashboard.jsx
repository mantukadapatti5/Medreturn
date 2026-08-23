import { useState, useEffect, useRef } from "react";
import { getImpactSummary, getRecentActivity } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";
import { useToast } from "../../components/ToastProvider";

const EVENT_ICON  = { collected: "📥", redistributed: "🎁", disposed: "🗑️" };
const EVENT_LABEL = { collected: "Collected from home", redistributed: "Redistributed to NGO", disposed: "Safely disposed" };

const CountUp = ({ value, duration = 700 }) => {
  const [display, setDisplay] = useState(value ?? 0);
  const prev = useRef(value ?? 0);
  useEffect(() => {
    const start = prev.current;
    const end = value ?? 0;
    if (start === end) return;
    const t0 = performance.now();
    const tick = (now) => {
      const p = Math.min((now - t0) / duration, 1);
      setDisplay(Math.round(start + (end - start) * p));
      if (p < 1) requestAnimationFrame(tick);
      else prev.current = end;
    };
    requestAnimationFrame(tick);
  }, [value, duration]);
  if (typeof value === "string") return <span>{value}</span>;
  return <span>{display?.toLocaleString?.("en-IN") ?? display}</span>;
};

const ImpactDashboard = () => {
  const { showToast } = useToast();
  const prevActivity = useRef(null);

  const { data: summary, pulse: sPulse, lastUpdated } = useLivePolling(
    async () => { try { return (await getImpactSummary()).data; } catch { return null; } },
    { intervalMs: 6000 }
  );
  const { data: actData, pulse: aPulse } = useLivePolling(
    async () => { try { return (await getRecentActivity()).data; } catch { return { activity: [] }; } },
    { intervalMs: 6000 }
  );

  const activity = actData?.activity || [];

  useEffect(() => {
    if (!activity.length) return;
    const latest = activity[0];
    if (prevActivity.current && latest.created_at !== prevActivity.current.created_at) {
      showToast(`${EVENT_LABEL[latest.event_type]}: ${latest.medicine_name} × ${latest.quantity}`, "live");
    }
    prevActivity.current = latest;
  }, [activity[0]?.created_at]); // eslint-disable-line

  if (!summary) return (
    <div className="flex items-center gap-3 p-10 text-slate-400">
      <span className="animate-spin text-2xl">⏳</span> Loading impact data...
    </div>
  );

  const cards = [
    { label: "Units Collected",    value: summary.total_units_collected,     color: "sky",     icon: "📥" },
    { label: "Redistributed",      value: summary.total_units_redistributed,  color: "emerald", icon: "🎁" },
    { label: "Safely Disposed",    value: summary.total_units_disposed,       color: "amber",   icon: "🗑️" },
    { label: "Citizens Engaged",   value: summary.total_citizens,             color: "purple",  icon: "👥" },
    { label: "NGOs Served",        value: summary.total_ngos_served,          color: "pink",    icon: "🏥" },
    { label: "Value Saved",        value: `₹${(summary.estimated_value_saved_inr||0).toLocaleString("en-IN")}`, color: "teal", icon: "💰" },
  ];

  const colorMap = {
    sky:     "bg-sky-50 border-sky-200 text-sky-700",
    emerald: "bg-emerald-50 border-emerald-200 text-emerald-700",
    amber:   "bg-amber-50 border-amber-200 text-amber-700",
    purple:  "bg-purple-50 border-purple-200 text-purple-700",
    pink:    "bg-pink-50 border-pink-200 text-pink-700",
    teal:    "bg-teal-50 border-teal-200 text-teal-700",
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">📊 Impact Dashboard</h1>
          <p className="mt-1 text-slate-500">Real-time — medicine waste prevented and lives helped.</p>
        </div>
        <LiveBadge pulse={sPulse || aPulse} lastUpdated={lastUpdated} />
      </div>

      {/* Pipeline strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: "Pending Pickups", value: summary.pending_pickups ?? 0,  icon: "🚚" },
          { label: "In Sorting",      value: summary.in_sorting_queue ?? 0,  icon: "🔬" },
          { label: "Total Donations", value: summary.total_donations ?? 0,   icon: "💊" },
          { label: "Events Today",    value: activity.length,                icon: "📈" },
        ].map(p => (
          <div key={p.label} className="rounded-2xl bg-white border border-slate-200 px-4 py-3 text-center shadow-sm">
            <p className="text-2xl mb-1">{p.icon}</p>
            <p className="text-xs text-slate-500 font-medium">{p.label}</p>
            <p className="font-bold text-slate-800 text-lg"><CountUp value={p.value} /></p>
          </div>
        ))}
      </div>

      {/* Main stat cards with count-up animation */}
      <div className="grid gap-4 md:grid-cols-3">
        {cards.map(c => (
          <div key={c.label}
            className={`rounded-2xl border p-5 transition-all duration-300 ${colorMap[c.color]} ${sPulse ? "shadow-md scale-[1.01]" : ""}`}>
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold uppercase tracking-widest opacity-70">{c.label}</p>
              <span className="text-xl">{c.icon}</span>
            </div>
            <p className="mt-3 text-3xl font-bold">
              {typeof c.value === "string" ? c.value : <CountUp value={c.value} />}
            </p>
          </div>
        ))}
      </div>

      {/* Weight metrics */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 text-center shadow-sm">
          <p className="text-3xl mb-1">⚖️</p>
          <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">Weight Redistributed</p>
          <p className="mt-2 text-2xl font-bold text-slate-800">{summary.weight_redistributed_kg} kg</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 text-center shadow-sm">
          <p className="text-3xl mb-1">🌱</p>
          <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">Waste Safely Prevented</p>
          <p className="mt-2 text-2xl font-bold text-slate-800">{summary.weight_safely_disposed_kg} kg</p>
        </div>
      </div>

      {/* Live activity feed */}
      <div className="rounded-3xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-800">Live Activity Feed</h2>
          <span className="text-xs text-slate-400">Refreshes every 6s</span>
        </div>
        {activity.length === 0 ? (
          <p className="p-8 text-center text-slate-400">No activity yet. Start by donating a medicine!</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {activity.map((a, i) => (
              <div key={i}
                className={`px-6 py-3 flex items-center justify-between transition-colors duration-500 ${i === 0 && aPulse ? "bg-purple-50" : ""}`}>
                <div className="flex items-center gap-3">
                  <span className="text-xl">{EVENT_ICON[a.event_type] || "📋"}</span>
                  <div>
                    <p className="text-sm font-medium text-slate-800">{EVENT_LABEL[a.event_type] || a.event_type}</p>
                    <p className="text-xs text-slate-500">{a.medicine_name} × {a.quantity}</p>
                  </div>
                </div>
                <p className="text-xs text-slate-400 shrink-0">{new Date(a.created_at).toLocaleTimeString("en-IN")}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ImpactDashboard;
