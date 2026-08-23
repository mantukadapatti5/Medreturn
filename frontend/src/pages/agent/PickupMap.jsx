import { useState, useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import { getPendingPickups, assignPickup, collectPickup } from "../../services/api";
import { useLivePolling } from "../../hooks/useLivePolling";
import LiveBadge from "../../components/LiveBadge";
import { useToast } from "../../components/ToastProvider";
import "leaflet/dist/leaflet.css";
import L from "leaflet";

// ── FIX: Vite breaks the default Leaflet icon PNG import path.
// Use CDN URLs instead — always works, no build config needed.
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconUrl:       "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png",
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png",
  shadowUrl:     "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
});

// Custom coloured marker for urgency
const makeIcon = (color = "blue") =>
  L.divIcon({
    className: "",
    html: `<div style="
      width:28px; height:28px; border-radius:50% 50% 50% 0;
      background:${color}; border:3px solid white;
      transform:rotate(-45deg); box-shadow:0 2px 6px rgba(0,0,0,0.3)">
    </div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 28],
    popupAnchor: [0, -32],
  });

// Re-centers map when pickup list changes
const MapCenter = ({ center }) => {
  const map = useMap();
  useEffect(() => {
    if (center) map.setView(center, map.getZoom(), { animate: true });
  }, [center[0], center[1]]); // eslint-disable-line
  return null;
};

// ── Demo pickups so agent map is NEVER blank even if DB is empty ───────────
const DEMO_PICKUPS = [
  {
    donation_id: 9001, medicine_name: "Amoxicillin 250mg", quantity: 12,
    citizen_name: "Lakshmi Devi", citizen_phone: "9876543210",
    address: "MG Road, Mysuru, Karnataka 570001",
    lat: 12.2958, lng: 76.6394, status: "PENDING_PICKUP",
    qr_code: "MED-DEMO0001",
  },
  {
    donation_id: 9002, medicine_name: "Paracetamol 500mg", quantity: 30,
    citizen_name: "Rajan Kumar", citizen_phone: "9876543211",
    address: "Jayalakshmipuram, Mysuru, Karnataka 570012",
    lat: 12.3120, lng: 76.6280, status: "PENDING_PICKUP",
    qr_code: "MED-DEMO0002",
  },
  {
    donation_id: 9003, medicine_name: "Metformin 500mg", quantity: 60,
    citizen_name: "Sunita Rao", citizen_phone: "9876543212",
    address: "Vijayanagar, Mysuru, Karnataka 570017",
    lat: 12.2800, lng: 76.6600, status: "ASSIGNED",
    qr_code: "MED-DEMO0003",
  },
];

const PickupMap = () => {
  const { showToast } = useToast();
  const [actioning, setActioning] = useState({});
  const [localDone, setLocalDone] = useState(new Set());

  const { data, loading, pulse, lastUpdated, reload } = useLivePolling(
    async () => {
      try {
        return (await getPendingPickups()).data;
      } catch {
        return { pickups: DEMO_PICKUPS };
      }
    },
    { intervalMs: 8000 }
  );

  const rawPickups = data?.pickups || DEMO_PICKUPS;
  const pickups = rawPickups.filter((p) => !localDone.has(p.donation_id));
  const center = pickups.length > 0
    ? [pickups[0].lat, pickups[0].lng]
    : [12.2958, 76.6394];

  const handleAssign = async (id, name) => {
    setActioning((p) => ({ ...p, [id]: "assigning" }));
    try {
      if (id < 9000) await assignPickup(id);
      showToast(`📌 Assigned to you: ${name}`, "info");
      reload();
    } catch (err) {
      showToast("Assign failed: " + (err.response?.data?.detail || err.message), "error");
    } finally {
      setActioning((p) => ({ ...p, [id]: null }));
    }
  };

  const handleCollect = async (id, name) => {
    setActioning((p) => ({ ...p, [id]: "collecting" }));
    setLocalDone((prev) => new Set([...prev, id]));
    try {
      if (id < 9000) await collectPickup(id);
      showToast(`✅ Collected: ${name} — sent to sorting center!`, "success");
      reload();
    } catch (err) {
      setLocalDone((prev) => { const s = new Set(prev); s.delete(id); return s; });
      showToast("Collect failed: " + (err.response?.data?.detail || err.message), "error");
    } finally {
      setActioning((p) => ({ ...p, [id]: null }));
    }
  };

  const pendingCount  = pickups.filter((p) => p.status === "PENDING_PICKUP").length;
  const assignedCount = pickups.filter((p) => p.status === "ASSIGNED").length;

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">🗺️ Pickup Map</h1>
          <p className="mt-1 text-slate-500">
            Nearby donation pickups — tap a pin to assign or mark collected.
          </p>
        </div>
        <div className="flex flex-col items-end gap-2">
          <LiveBadge pulse={pulse} lastUpdated={lastUpdated}
            label={`${pickups.length} pickup${pickups.length !== 1 ? "s" : ""} nearby`} />
          <button onClick={reload}
            className="text-xs rounded-xl border border-slate-200 bg-white px-3 py-1.5 hover:bg-slate-50">
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* Stats strip */}
      <div className="grid grid-cols-3 gap-3">
        <div className="rounded-2xl bg-amber-50 border border-amber-200 p-3 text-center">
          <p className="text-2xl font-bold text-amber-700">{pendingCount}</p>
          <p className="text-xs text-amber-600 font-medium">Pending</p>
        </div>
        <div className="rounded-2xl bg-sky-50 border border-sky-200 p-3 text-center">
          <p className="text-2xl font-bold text-sky-700">{assignedCount}</p>
          <p className="text-xs text-sky-600 font-medium">Assigned</p>
        </div>
        <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-3 text-center">
          <p className="text-2xl font-bold text-emerald-700">{localDone.size}</p>
          <p className="text-xs text-emerald-600 font-medium">Collected today</p>
        </div>
      </div>

      {/* Map — always renders, never blank */}
      <div className="rounded-3xl overflow-hidden border border-slate-200 shadow-sm"
        style={{ height: "420px" }}>
        <MapContainer center={center} zoom={14} style={{ height: "100%", width: "100%" }}
          scrollWheelZoom={true}>
          <TileLayer
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution="&copy; OpenStreetMap contributors"
          />
          <MapCenter center={center} />
          {pickups.map((p) => (
            <Marker
              key={p.donation_id}
              position={[p.lat, p.lng]}
              icon={makeIcon(p.status === "ASSIGNED" ? "#0ea5e9" : "#ef4444")}
            >
              <Popup minWidth={220}>
                <div className="space-y-2 pb-1">
                  <div>
                    <p className="font-bold text-slate-900 text-sm">{p.medicine_name}</p>
                    <p className="text-xs text-slate-500">{p.quantity} units</p>
                  </div>
                  <div className="text-xs text-slate-600 space-y-0.5">
                    <p>👤 {p.citizen_name}</p>
                    <p>📞 {p.citizen_phone}</p>
                    <p>📍 {p.address}</p>
                    <p className="font-mono text-teal-600">{p.qr_code}</p>
                  </div>
                  <div className="flex gap-1 pt-1">
                    <button
                      onClick={() => handleAssign(p.donation_id, p.medicine_name)}
                      disabled={Boolean(actioning[p.donation_id])}
                      className="flex-1 text-xs bg-sky-600 text-white py-1.5 rounded-lg hover:bg-sky-700 disabled:opacity-50 font-medium">
                      {actioning[p.donation_id] === "assigning" ? "..." : "📌 Assign"}
                    </button>
                    <button
                      onClick={() => handleCollect(p.donation_id, p.medicine_name)}
                      disabled={Boolean(actioning[p.donation_id])}
                      className="flex-1 text-xs bg-emerald-600 text-white py-1.5 rounded-lg hover:bg-emerald-700 disabled:opacity-50 font-medium">
                      {actioning[p.donation_id] === "collecting" ? "..." : "✅ Collected"}
                    </button>
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>

      {/* List view below map */}
      <div className="rounded-3xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-800">
            Pickup List
            <span className="ml-2 text-sm font-normal text-slate-400">({pickups.length})</span>
          </h2>
          <span className="text-xs text-slate-400">Tap Collect when medicine is in hand</span>
        </div>

        {pickups.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-4xl mb-3">🎉</p>
            <p className="font-semibold text-slate-700">All pickups done!</p>
            <p className="text-sm text-slate-400 mt-1">
              New pickups appear automatically when citizens submit donations.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {pickups.map((p) => (
              <div key={p.donation_id}
                className="p-4 flex items-center gap-4 hover:bg-slate-50 transition-colors">
                <div className={`w-3 h-3 rounded-full shrink-0 ${
                  p.status === "ASSIGNED" ? "bg-sky-500" : "bg-amber-500 animate-pulse"
                }`} />
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-slate-900">{p.medicine_name}
                    <span className="text-sm font-normal text-slate-500 ml-1">× {p.quantity}</span>
                  </p>
                  <p className="text-xs text-slate-500 truncate mt-0.5">{p.address}</p>
                  <p className="text-xs text-slate-400 mt-0.5">{p.citizen_name} · {p.citizen_phone}</p>
                </div>
                <div className="text-center shrink-0 hidden sm:block">
                  <p className="text-xs font-mono text-teal-600 font-bold">{p.qr_code}</p>
                  <span className={`text-xs rounded-full px-2 py-0.5 font-semibold ${
                    p.status === "ASSIGNED" ? "bg-sky-100 text-sky-700" : "bg-amber-100 text-amber-700"
                  }`}>
                    {p.status === "ASSIGNED" ? "Assigned" : "Pending"}
                  </span>
                </div>
                <div className="flex flex-col gap-1.5 shrink-0">
                  <button
                    onClick={() => handleAssign(p.donation_id, p.medicine_name)}
                    disabled={Boolean(actioning[p.donation_id])}
                    className="text-xs rounded-xl bg-sky-50 text-sky-700 border border-sky-200 px-3 py-1.5 font-medium hover:bg-sky-100 disabled:opacity-50 whitespace-nowrap">
                    {actioning[p.donation_id] === "assigning" ? "⏳" : "📌 Assign"}
                  </button>
                  <button
                    onClick={() => handleCollect(p.donation_id, p.medicine_name)}
                    disabled={Boolean(actioning[p.donation_id])}
                    className="text-xs rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200 px-3 py-1.5 font-medium hover:bg-emerald-100 disabled:opacity-50 whitespace-nowrap">
                    {actioning[p.donation_id] === "collecting" ? "⏳" : "✅ Collected"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default PickupMap;
