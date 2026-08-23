import { useState } from "react";
import { getReinspectionQueue, reinspectMedicine, confirmHandover } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";
import { useToast } from "../../components/ToastProvider";

const ReverificationQueue = () => {
  const { showToast } = useToast();
  const [busy, setBusy] = useState({});
  const [done, setDone] = useState({});

  const { data, loading, pulse, lastUpdated, reload } = useLivePolling(
    async () => { try { return (await getReinspectionQueue()).data; } catch { return { requests: [] }; } },
    { intervalMs: 8000 }
  );

  const requests = data?.requests || [];

  const handleApprove = async (batchId, name) => {
    setBusy((p) => ({ ...p, [batchId]: true }));
    try {
      const verifyRes = await reinspectMedicine({
        batch_id: batchId,
        packaging_intact: true,
        storage_temp_c: 25,
        anomaly_detected: false,
        physical_condition: "GOOD",
        label_condition: "INTACT",
      });

      if (verifyRes.data.status === "READY_FOR_HANDOVER") {
        const handoverRes = await confirmHandover(batchId);
        setDone((p) => ({ ...p, [batchId]: handoverRes.data }));
        showToast(`✅ ${name} re-verified and handed over to NGO`, "success");
      } else {
        setDone((p) => ({ ...p, [batchId]: verifyRes.data }));
        showToast(`♻️ ${name} failed re-verification → sent to disposal`, "info");
      }
      reload();
    } catch (err) {
      showToast("Re-verification failed: " + (err.response?.data?.detail || err.message), "error");
    } finally {
      setBusy((p) => ({ ...p, [batchId]: false }));
    }
  };

  const handleFlag = async (batchId, name) => {
    setBusy((p) => ({ ...p, [batchId]: true }));
    try {
      const verifyRes = await reinspectMedicine({
        batch_id: batchId,
        packaging_intact: false,
        storage_temp_c: 25,
        anomaly_detected: true,
        physical_condition: "DAMAGED",
        label_condition: "INTACT",
        inspection_notes: "Flagged by sorter during re-verification.",
      });
      setDone((p) => ({ ...p, [batchId]: verifyRes.data }));
      showToast(`⚠️ ${name} flagged → sent to disposal`, "info");
      reload();
    } catch (err) {
      showToast("Failed to flag: " + (err.response?.data?.detail || err.message), "error");
    } finally {
      setBusy((p) => ({ ...p, [batchId]: false }));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">🔁 NGO Requests</h1>
          <p className="mt-1 text-slate-500">
            Physically re-verify a batch before it's handed over to the requesting NGO.
          </p>
        </div>
        <LiveBadge pulse={pulse} lastUpdated={lastUpdated} label={`${requests.length} awaiting re-verification`} />
      </div>

      {loading && requests.length === 0 ? (
        <p className="text-center text-slate-400 animate-pulse py-12">Loading requests...</p>
      ) : requests.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-14 text-center shadow-sm">
          <p className="text-5xl mb-3">🎉</p>
          <p className="font-semibold text-slate-700">No NGO requests waiting.</p>
          <p className="text-sm text-slate-400 mt-1">
            When an NGO requests a batch from the Marketplace, it appears here for final re-verification.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {requests.map((item) => {
            const result = done[item.batch_id];
            const isBusy = busy[item.batch_id];
            return (
              <div
                key={item.batch_id}
                className={`rounded-3xl border bg-white p-6 shadow-sm transition-all duration-300 ${
                  result ? "border-emerald-300 bg-emerald-50/20" : pulse ? "border-teal-200" : "border-slate-200"
                }`}
              >
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="font-bold text-slate-900 text-lg">{item.medicine_name}</h3>
                    <p className="text-sm text-slate-500">Qty: {item.quantity} units · NGO #{item.ngo_id}</p>
                  </div>
                  <span className="text-xs font-mono text-slate-400 bg-slate-100 px-2 py-1 rounded-lg">
                    ID:{item.batch_id}
                  </span>
                </div>

                {item.requested_at && (
                  <p className="text-xs text-slate-400 mb-4">
                    Requested {new Date(item.requested_at).toLocaleString("en-IN")}
                  </p>
                )}

                {!result ? (
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleApprove(item.batch_id, item.medicine_name)}
                      disabled={isBusy}
                      className="flex-1 rounded-xl bg-teal-600 text-white py-3 text-sm font-semibold hover:bg-teal-700 disabled:opacity-50 transition-colors"
                    >
                      {isBusy ? (
                        <span className="flex items-center justify-center gap-2">
                          <span className="animate-spin">🔬</span>Verifying...
                        </span>
                      ) : (
                        "✅ Re-verify & Handover"
                      )}
                    </button>
                    <button
                      onClick={() => handleFlag(item.batch_id, item.medicine_name)}
                      disabled={isBusy}
                      className="flex-1 rounded-xl bg-red-50 text-red-700 border border-red-200 py-3 text-sm font-semibold hover:bg-red-100 disabled:opacity-50"
                    >
                      {isBusy ? "..." : "⚠️ Flag Issue"}
                    </button>
                  </div>
                ) : (
                  <div className="rounded-2xl p-4 bg-emerald-50 border-2 border-emerald-300">
                    <p className="text-sm font-semibold text-emerald-700">{result.message}</p>
                    {result.transaction_reference && (
                      <p className="text-xs font-mono text-slate-500 mt-2">
                        Transaction Ref: {result.transaction_reference}
                      </p>
                    )}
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

export default ReverificationQueue;
