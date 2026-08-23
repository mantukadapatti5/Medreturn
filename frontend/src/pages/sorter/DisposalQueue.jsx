import { useState } from "react";
import { getDisposalQueue, confirmDisposal } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";
import { useToast } from "../../components/ToastProvider";

const DisposalQueue = () => {
  const { showToast } = useToast();
  const [disposing, setDisposing] = useState({});
  const [completed, setCompleted] = useState({});

  const { data, loading, pulse, lastUpdated, reload } = useLivePolling(
    async () => (await getDisposalQueue()).data,
    { intervalMs: 10000 }
  );

  const queue = data?.queue || [];
  const facilities = data?.facilities || [
    "GreenCycle Pharma Waste Pvt Ltd - Mysuru",
    "SafeDispose Biomedical - Bengaluru",
    "EcoPharm Disposal Unit - Mandya",
  ];

  const handleDispose = async (batchId, medicineName, facility) => {
    setDisposing((p) => ({ ...p, [batchId]: facility }));
    try {
      const res = await confirmDisposal({ batch_id: batchId, facility });
      setCompleted((p) => ({ ...p, [batchId]: res.data }));
      showToast(`♻️ ${medicineName} safely disposed at ${facility.split(" - ")[0]}`, "success");
      reload();
    } catch (err) {
      showToast("Disposal failed: " + (err.response?.data?.detail || err.message), "error");
    } finally {
      setDisposing((p) => ({ ...p, [batchId]: null }));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Disposal Queue</h1>
          <p className="mt-1 text-slate-500">Expired medicines awaiting CPCB-compliant safe disposal.</p>
        </div>
        <LiveBadge pulse={pulse} lastUpdated={lastUpdated} label={`${queue.length} awaiting disposal`} />
      </div>

      <div className="rounded-2xl bg-slate-50 border border-slate-200 p-4">
        <p className="text-xs font-semibold text-slate-600 mb-2">Licensed Disposal Facilities</p>
        <div className="flex flex-wrap gap-2">
          {facilities.map(f => (
            <span key={f} className="rounded-full bg-white border border-slate-300 text-xs px-3 py-1 text-slate-600">
              🏭 {f}
            </span>
          ))}
        </div>
      </div>

      {loading && queue.length === 0 ? (
        <p className="text-slate-400 animate-pulse">Loading disposal queue...</p>
      ) : queue.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-14 text-center shadow-sm">
          <p className="text-5xl mb-3">♻️</p>
          <p className="font-semibold text-slate-700">No medicines awaiting disposal.</p>
          <p className="text-sm text-slate-400 mt-1">Items appear here when sorter classifies a batch as expired.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {queue.map((item) => {
            const done = completed[item.batch_id];
            const isBusy = disposing[item.batch_id];
            return (
              <div key={item.batch_id}
                className={`rounded-3xl border p-6 transition-all shadow-sm ${
                  done ? "border-emerald-300 bg-emerald-50" : "border-red-200 bg-red-50"
                }`}>
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="font-bold text-slate-900">{item.medicine_name} × {item.quantity}</h3>
                    <p className="text-xs text-red-600 mt-0.5 font-semibold">
                      ⚠️ {(item.confidence_score * 100).toFixed(0)}% expired confidence
                    </p>
                  </div>
                  {done && (
                    <span className="rounded-full bg-emerald-100 text-emerald-700 text-xs font-bold px-3 py-1">
                      ✅ Disposed
                    </span>
                  )}
                </div>

                {!done ? (
                  <div>
                    <p className="text-xs font-semibold text-slate-600 mb-2">Select disposal facility:</p>
                    <div className="flex flex-wrap gap-2">
                      {facilities.map((f) => (
                        <button key={f}
                          onClick={() => handleDispose(item.batch_id, item.medicine_name, f)}
                          disabled={Boolean(isBusy)}
                          className="rounded-xl bg-white border border-red-300 text-red-700 px-3 py-2 text-xs font-medium hover:bg-red-100 disabled:opacity-50">
                          {isBusy === f ? "⏳ Processing..." : `♻️ ${f.split(" - ")[0]}`}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="space-y-1">
                    <p className="text-sm text-emerald-700 font-medium">{done.message}</p>
                    <p className="text-xs font-mono text-slate-500">Transaction Ref: {done.transaction_reference}</p>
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

export default DisposalQueue;
