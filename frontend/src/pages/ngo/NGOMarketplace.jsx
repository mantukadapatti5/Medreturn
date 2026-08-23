import { useState } from "react";
import { getAvailableMeds, requestBatch } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";
import { useToast } from "../../components/ToastProvider";

const NGOMarketplace = () => {
  const { showToast } = useToast();
  const [requesting, setRequesting] = useState({});
  const [requested, setRequested]   = useState({});

  const { data, loading, pulse, lastUpdated, reload } = useLivePolling(
    async () => { try { return (await getAvailableMeds()).data; } catch { return { available: [] }; } },
    { intervalMs: 8000 }
  );

  const items      = data?.available || [];
  const totalUnits = items.reduce((s, i) => s + (i.quantity || 0), 0);

  const handleRequest = async (batchId, name) => {
    setRequesting(p => ({ ...p, [batchId]: true }));
    setRequested(p => ({ ...p, [batchId]: true }));
    try {
      await requestBatch({ batch_id: batchId });
      showToast(`🎁 Requested: ${name} — sent to inventory for processing!`, "success");
      reload();
    } catch (err) {
      setRequested(p => ({ ...p, [batchId]: false }));
      showToast(err.response?.data?.detail || "Request failed.", "error");
    } finally {
      setRequesting(p => ({ ...p, [batchId]: false }));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">🏥 Medicine Marketplace</h1>
          <p className="mt-1 text-slate-500">Valid donated medicines — ML verified — free for your patients.</p>
        </div>
        <LiveBadge pulse={pulse} lastUpdated={lastUpdated} label={`${items.length} batches available`} />
      </div>

      {items.length > 0 && (
        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-4 text-center">
            <p className="text-2xl font-bold text-emerald-700">{items.length}</p>
            <p className="text-xs text-emerald-600 font-medium">Batches Available</p>
          </div>
          <div className="rounded-2xl bg-sky-50 border border-sky-200 p-4 text-center">
            <p className="text-2xl font-bold text-sky-700">{totalUnits}</p>
            <p className="text-xs text-sky-600 font-medium">Total Units</p>
          </div>
        </div>
      )}

      {loading && items.length === 0 ? (
        <div className="grid gap-4 md:grid-cols-3">
          {[1,2,3].map(i => <div key={i} className="h-48 rounded-3xl border border-slate-200 bg-white animate-pulse" />)}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-14 text-center shadow-sm">
          <p className="text-5xl mb-3">🏥</p>
          <p className="font-semibold text-slate-700">No medicines available right now.</p>
          <p className="text-sm text-slate-400 mt-1">New batches appear when sorters classify collected medicines.</p>
          <p className="text-xs text-slate-400 mt-1">Page refreshes every 8 seconds automatically.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-3">
          {items.map(m => {
            const isReq  = requested[m.batch_id];
            const isBusy = requesting[m.batch_id];
            return (
              <div key={m.batch_id}
                className={`rounded-3xl border bg-white p-6 shadow-sm flex flex-col transition-all duration-300 hover:shadow-md ${
                  isReq  ? "border-emerald-300 bg-emerald-50/40" :
                  pulse  ? "border-teal-200" : "border-slate-200"
                }`}>
                <div className="flex items-center justify-between mb-3">
                  <span className="rounded-full bg-emerald-100 text-emerald-700 text-xs font-bold px-2.5 py-1">
                    ✅ {(m.confidence_score * 100).toFixed(0)}% verified safe
                  </span>
                  <span className="text-xs text-slate-400 font-mono">#{m.batch_id}</span>
                </div>
                <h3 className="font-bold text-slate-900 text-lg">{m.medicine_name}</h3>
                <p className="text-sm text-slate-500 mt-1">
                  <span className="font-semibold text-slate-700">{m.quantity}</span> units available
                </p>
                {m.sorted_at && (
                  <p className="text-xs text-slate-400 mt-1">
                    Sorted: {new Date(m.sorted_at).toLocaleDateString("en-IN")}
                  </p>
                )}
                <div className="flex-1" />
                <button
                  onClick={() => !isReq && handleRequest(m.batch_id, m.medicine_name)}
                  disabled={isBusy || isReq}
                  className={`mt-4 w-full rounded-2xl py-2.5 text-sm font-semibold transition-all ${
                    isReq
                      ? "bg-emerald-100 text-emerald-700 cursor-default"
                      : "bg-sky-600 text-white hover:bg-sky-700 hover:shadow-md disabled:opacity-50"
                  }`}>
                  {isBusy ? "⏳ Requesting..." : isReq ? "✅ Requested" : "Request This Batch"}
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default NGOMarketplace;
