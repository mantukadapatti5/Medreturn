import { getTransactionHistory } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";

const ACTION_STYLES = {
  DISPOSED:                 "bg-red-50 text-red-700 border-red-200",
  REDISTRIBUTED:            "bg-emerald-50 text-emerald-700 border-emerald-200",
  REVERIFICATION_PASSED:    "bg-emerald-50 text-emerald-700 border-emerald-200",
  REVERIFICATION_FAILED:    "bg-red-50 text-red-700 border-red-200",
  REDISTRIBUTION_REQUESTED: "bg-sky-50 text-sky-700 border-sky-200",
  collected:                "bg-sky-50 text-sky-700 border-sky-200",
  disposed:                 "bg-red-50 text-red-700 border-red-200",
  redistributed:            "bg-emerald-50 text-emerald-700 border-emerald-200",
  sorted_valid:             "bg-purple-50 text-purple-700 border-purple-200",
  sorted_expired:           "bg-amber-50 text-amber-700 border-amber-200",
};

const styleFor = (action) => ACTION_STYLES[action] || "bg-slate-50 text-slate-700 border-slate-200";

const TransactionHistory = () => {
  const { data, loading, pulse, lastUpdated } = useLivePolling(
    async () => { try { return (await getTransactionHistory(100)).data; } catch { return { transactions: [] }; } },
    { intervalMs: 10000 }
  );

  const transactions = data?.transactions || [];

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">🧾 Transaction History</h1>
          <p className="mt-1 text-slate-500">
            Every recorded event across all 5 portals — pickups, sorting, NGO handovers, and disposals.
          </p>
        </div>
        <LiveBadge pulse={pulse} lastUpdated={lastUpdated} label={`${transactions.length} records`} />
      </div>

      {loading && transactions.length === 0 ? (
        <p className="text-center text-slate-400 animate-pulse py-12">Loading transaction history...</p>
      ) : transactions.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-14 text-center shadow-sm">
          <p className="text-5xl mb-3">🧾</p>
          <p className="font-semibold text-slate-700">No transactions recorded yet.</p>
          <p className="text-sm text-slate-400 mt-1">
            Entries appear here as citizens donate, agents collect, sorters classify, NGOs request, and disposals are confirmed.
          </p>
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-400">
              <tr>
                <th className="text-left px-4 py-3 font-semibold">Action</th>
                <th className="text-left px-4 py-3 font-semibold">Entity</th>
                <th className="text-left px-4 py-3 font-semibold">Actor</th>
                <th className="text-left px-4 py-3 font-semibold">Reference</th>
                <th className="text-left px-4 py-3 font-semibold">When</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((tx, i) => (
                <tr key={i} className="border-b border-slate-100 last:border-0 hover:bg-slate-50/60">
                  <td className="px-4 py-3">
                    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-bold ${styleFor(tx.action)}`}>
                      {tx.action}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-700">
                    <span className="text-slate-400 mr-1">{tx.entity_type}</span>{tx.entity_id}
                  </td>
                  <td className="px-4 py-3 text-slate-500 capitalize">{tx.actor_role || "—"}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-400">{tx.transaction_reference || "—"}</td>
                  <td className="px-4 py-3 text-slate-500 text-xs">
                    {tx.created_at ? new Date(tx.created_at).toLocaleString("en-IN") : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default TransactionHistory;
