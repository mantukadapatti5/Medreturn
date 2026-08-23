import { useState } from "react";
import { getSortingQueue, classifyDonation } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";
import { useToast } from "../../components/ToastProvider";

const getDaysInfo = (s) => {
  if (!s) return null;
  try { return Math.round((new Date(s) - new Date()) / 86400000); } catch { return null; }
};

const SorterDashboard = () => {
  const { showToast } = useToast();
  const [results, setResults]         = useState({});
  const [classifying, setClassifying] = useState({});

  const { data, loading, pulse, lastUpdated, reload } = useLivePolling(
    async () => { try { return (await getSortingQueue()).data; } catch { return { queue: [] }; } },
    { intervalMs: 8000 }
  );

  const queue        = data?.queue || [];
  const classified   = Object.values(results).filter(r => !r.error);
  const validCount   = classified.filter(r => r.classification === "valid").length;
  const expiredCount = classified.filter(r => r.classification === "expired").length;

  const handleClassify = async (id, name, pkg) => {
    setClassifying(p => ({ ...p, [id]: true }));
    try {
      const res = await classifyDonation({ donation_id: id, packaging_intact: pkg, storage_temp_c: 25 });
      const r = res.data;
      setResults(p => ({ ...p, [id]: r }));
      showToast(
        r.classification === "valid"
          ? `✅ ${name} VALID (${(r.confidence_score*100).toFixed(0)}%) → NGO Marketplace`
          : `♻️ ${name} EXPIRED → Disposal Queue`,
        r.classification === "valid" ? "success" : "info"
      );
      reload();
    } catch (err) {
      const msg = err.response?.data?.detail || err.message;
      setResults(p => ({ ...p, [id]: { error: msg } }));
      showToast("Failed: " + msg, "error");
    } finally {
      setClassifying(p => ({ ...p, [id]: false }));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">🔬 Sorting Center</h1>
          <p className="mt-1 text-slate-500">Classify with ML — valid goes to NGO, expired goes to disposal.</p>
        </div>
        <LiveBadge pulse={pulse} lastUpdated={lastUpdated} label={`${queue.length} in queue`} />
      </div>

      <div className="rounded-2xl bg-slate-50 border border-slate-200 p-4 flex flex-wrap gap-4 text-xs font-medium">
        <span className="flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-emerald-500 inline-block" />Future expiry → VALID → NGO</span>
        <span className="flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-red-500 inline-block" />Past expiry → EXPIRED → Dispose</span>
        <span className="flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-amber-400 inline-block" />Damaged packaging → lower confidence</span>
      </div>

      {classified.length > 0 && (
        <div className="grid grid-cols-3 gap-3">
          {[
            { l: "Classified",        v: classified.length, c: "bg-slate-50 border-slate-200 text-slate-700" },
            { l: "Valid → NGO",       v: validCount,         c: "bg-emerald-50 border-emerald-200 text-emerald-700" },
            { l: "Expired → Dispose", v: expiredCount,       c: "bg-red-50 border-red-200 text-red-700" },
          ].map(s => (
            <div key={s.l} className={`rounded-2xl border p-4 text-center ${s.c}`}>
              <p className="text-2xl font-bold">{s.v}</p>
              <p className="text-xs font-medium mt-1">{s.l}</p>
            </div>
          ))}
        </div>
      )}

      {loading && queue.length === 0 ? (
        <p className="text-center text-slate-400 animate-pulse py-12">Loading queue...</p>
      ) : queue.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-14 text-center shadow-sm">
          <p className="text-5xl mb-3">🎉</p>
          <p className="font-semibold text-slate-700">All sorted! Queue is empty.</p>
          <p className="text-sm text-slate-400 mt-1">New medicines appear when agents collect donations.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {queue.map(item => {
            const result  = results[item.donation_id];
            const busy    = classifying[item.donation_id];
            const days    = getDaysInfo(item.expiry_date);
            const expired = days !== null && days < 0;
            return (
              <div key={item.donation_id}
                className={`rounded-3xl border bg-white p-6 shadow-sm transition-all duration-300 ${
                  result?.classification === "valid"   ? "border-emerald-300 bg-emerald-50/20" :
                  result?.classification === "expired" ? "border-red-300 bg-red-50/20" :
                  pulse ? "border-teal-200" : "border-slate-200"
                }`}>
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="font-bold text-slate-900 text-lg">{item.medicine_name}</h3>
                    <p className="text-sm text-slate-500">Qty: {item.quantity} units</p>
                  </div>
                  <span className="text-xs font-mono text-slate-400 bg-slate-100 px-2 py-1 rounded-lg">
                    ID:{item.donation_id}
                  </span>
                </div>

                {item.expiry_date && (
                  <div className={`rounded-xl px-4 py-3 mb-4 flex items-center justify-between ${
                    expired ? "bg-red-50 border border-red-200" : "bg-emerald-50 border border-emerald-200"
                  }`}>
                    <div>
                      <p className="text-xs font-semibold opacity-60 uppercase tracking-wide">Expiry Date</p>
                      <p className={`font-bold text-sm mt-0.5 ${expired ? "text-red-700" : "text-emerald-700"}`}>
                        {item.expiry_date}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className={`text-sm font-bold ${expired ? "text-red-700" : "text-emerald-700"}`}>
                        {days !== null ? (expired ? `${Math.abs(days)} days ago` : `${days} days left`) : "Unknown"}
                      </p>
                      <span className={`text-xs rounded-full px-2 py-0.5 font-bold ${
                        expired ? "bg-red-100 text-red-700" : "bg-emerald-100 text-emerald-700"
                      }`}>
                        {expired ? "⛔ EXPIRED" : "✅ VALID DATE"}
                      </span>
                    </div>
                  </div>
                )}

                {!result && (
                  <div className="space-y-2">
                    <p className="text-xs text-slate-500 font-medium">Check packaging condition:</p>
                    <div className="flex gap-2">
                      <button onClick={() => handleClassify(item.donation_id, item.medicine_name, true)}
                        disabled={busy}
                        className="flex-1 rounded-xl bg-teal-600 text-white py-3 text-sm font-semibold hover:bg-teal-700 disabled:opacity-50 transition-colors">
                        {busy
                          ? <span className="flex items-center justify-center gap-2"><span className="animate-spin">🔬</span>Analyzing...</span>
                          : "✅ Intact Packaging"}
                      </button>
                      <button onClick={() => handleClassify(item.donation_id, item.medicine_name, false)}
                        disabled={busy}
                        className="flex-1 rounded-xl bg-red-50 text-red-700 border border-red-200 py-3 text-sm font-semibold hover:bg-red-100 disabled:opacity-50">
                        {busy ? "..." : "⚠️ Damaged"}
                      </button>
                    </div>
                  </div>
                )}

                {result && !result.error && (
                  <div className={`rounded-2xl p-4 ${
                    result.classification === "valid"
                      ? "bg-emerald-50 border-2 border-emerald-300"
                      : "bg-red-50 border-2 border-red-300"
                  }`}>
                    <p className={`text-lg font-bold mb-3 ${
                      result.classification === "valid" ? "text-emerald-700" : "text-red-700"
                    }`}>
                      {result.classification === "valid"
                        ? "✅ VALID — Sent to NGO Marketplace"
                        : "🗑️ EXPIRED — Sent to Disposal Queue"}
                    </p>
                    <div className="mb-3">
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-slate-500">ML Confidence</span>
                        <span className="font-bold text-slate-700">{(result.confidence_score*100).toFixed(1)}%</span>
                      </div>
                      <div className="h-2.5 bg-white rounded-full overflow-hidden border border-slate-200">
                        <div
                          className={`h-full rounded-full transition-all duration-700 ${
                            result.classification === "valid" ? "bg-emerald-500" : "bg-red-500"
                          }`}
                          style={{ width: `${result.confidence_score * 100}%` }}
                        />
                      </div>
                    </div>
                    {result.days_remaining != null && (
                      <p className="text-xs font-semibold text-slate-600 mb-2">
                        {result.classification === "valid"
                          ? `📅 ${result.days_remaining} days until expiry`
                          : `📅 Expired ${Math.abs(result.days_since_expiry || 0)} days ago`}
                      </p>
                    )}
                    <p className="text-xs text-slate-600 leading-relaxed mb-3">{result.reasoning}</p>
                    <div className={`rounded-xl px-3 py-2 text-xs font-bold text-center ${
                      result.classification === "valid"
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-red-100 text-red-800"
                    }`}>
                      Next → {result.classification === "valid"
                        ? "NGO sees this in Marketplace"
                        : "Go to Disposal Queue tab"}
                    </div>
                  </div>
                )}

                {result?.error && (
                  <div className="rounded-xl bg-red-50 border border-red-200 p-3 text-xs text-red-700">
                    <p className="font-bold">Error: {result.error}</p>
                    <button
                      onClick={() => setResults(p => { const n = {...p}; delete n[item.donation_id]; return n; })}
                      className="mt-1 underline">
                      Try again
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default SorterDashboard;
