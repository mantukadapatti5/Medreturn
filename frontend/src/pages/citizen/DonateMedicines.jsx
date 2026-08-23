import { useState } from "react";
import { createDonation } from "../../services/api";
import { useToast } from "../../components/ToastProvider";

const COMMON_MEDICINES = [
  "Amoxicillin 250mg", "Paracetamol 500mg", "Metformin 500mg",
  "Atorvastatin 10mg", "Vitamin D3 Tablets", "Azithromycin 250mg",
  "Omeprazole 20mg", "Cetirizine 10mg", "Insulin Glargine",
];

const DonateMedicines = () => {
  const { showToast } = useToast();
  const [form, setForm] = useState({
    medicine_name: "", quantity: 1, expiry_date: "",
    pickup_address: "", pickup_slot: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [showSuggestions, setShowSuggestions] = useState(false);

  const filtered = COMMON_MEDICINES.filter(m =>
    m.toLowerCase().includes(form.medicine_name.toLowerCase()) &&
    form.medicine_name.length > 0
  );

  const isExpired = form.expiry_date && new Date(form.expiry_date) < new Date();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.medicine_name.trim()) { showToast("Please enter the medicine name.", "error"); return; }
    if (!form.pickup_address.trim()) { showToast("Please enter your pickup address.", "error"); return; }
    setSubmitting(true);
    try {
      const res = await createDonation({
        ...form,
        quantity: Number(form.quantity),
        expiry_date: form.expiry_date || null,
        pickup_slot: form.pickup_slot ? new Date(form.pickup_slot).toISOString() : null,
      });
      setResult(res.data);
      showToast("Donation submitted! Agent will contact you soon.", "success");
      setForm({ medicine_name: "", quantity: 1, expiry_date: "", pickup_address: "", pickup_slot: "" });
    } catch (err) {
      showToast(err.response?.data?.detail || "Submission failed. Try again.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  if (result) return (
    <div className="max-w-lg mx-auto mt-10 rounded-3xl border-2 border-emerald-300 bg-emerald-50 p-8 text-center shadow-lg">
      <div className="text-6xl mb-4 animate-bounce">✅</div>
      <h2 className="text-2xl font-bold text-emerald-800">Thank you for donating!</h2>
      <p className="mt-2 text-emerald-700">Your medicine will reach someone who needs it.</p>
      <div className="mt-6 rounded-2xl bg-white p-5 text-left space-y-3 shadow-sm">
        <div>
          <p className="text-xs text-slate-400 uppercase tracking-wide">QR Code Reference</p>
          <p className="text-xl font-mono font-bold text-teal-700 mt-0.5">{result.qr_code}</p>
        </div>
        <div>
          <p className="text-xs text-slate-400 uppercase tracking-wide">Medicine</p>
          <p className="font-semibold text-slate-800">{result.medicine_name} × {result.quantity}</p>
        </div>
        <div>
          <p className="text-xs text-slate-400 uppercase tracking-wide">Status</p>
          <span className="rounded-full bg-amber-100 text-amber-700 px-3 py-1 text-xs font-bold">
            ⏳ {result.status?.replace(/_/g, " ")}
          </span>
        </div>
      </div>
      <p className="mt-4 text-sm text-emerald-600">Keep your QR code ready for the pickup agent.</p>
      <button onClick={() => setResult(null)}
        className="mt-5 rounded-2xl bg-emerald-600 text-white px-6 py-3 font-semibold hover:bg-emerald-700 transition-colors">
        Donate Another Medicine
      </button>
    </div>
  );

  return (
    <div className="max-w-lg mx-auto mt-6">
      <div className="text-center mb-8">
        <div className="text-5xl mb-3">💊</div>
        <h1 className="text-3xl font-bold text-slate-900">Donate Unused Medicines</h1>
        <p className="mt-2 text-slate-500">Free pickup from your home. We sort and send to those in need.</p>
      </div>

      <form onSubmit={handleSubmit}
        className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">

        <div className="relative">
          <label className="block text-sm font-semibold text-slate-700 mb-1">Medicine Name *</label>
          <input type="text" value={form.medicine_name}
            onChange={(e) => { setForm({ ...form, medicine_name: e.target.value }); setShowSuggestions(true); }}
            onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
            placeholder="e.g. Amoxicillin 250mg"
            className="w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
          {showSuggestions && filtered.length > 0 && (
            <div className="absolute z-10 w-full mt-1 bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden">
              {filtered.map((m) => (
                <button key={m} type="button"
                  onMouseDown={() => { setForm({ ...form, medicine_name: m }); setShowSuggestions(false); }}
                  className="w-full text-left px-4 py-2.5 text-sm hover:bg-teal-50 text-slate-700">
                  {m}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">Quantity *</label>
            <input type="number" min={1} value={form.quantity}
              onChange={(e) => setForm({ ...form, quantity: e.target.value })}
              className="w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />
          </div>
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">Expiry Date</label>
            <input type="date" value={form.expiry_date}
              onChange={(e) => setForm({ ...form, expiry_date: e.target.value })}
              className="w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />
            {isExpired && (
              <p className="text-xs text-amber-600 mt-1">⚠️ Expired — still accepted for safe disposal.</p>
            )}
          </div>
        </div>

        <div>
          <label className="block text-sm font-semibold text-slate-700 mb-1">Pickup Address *</label>
          <textarea rows={2} value={form.pickup_address}
            onChange={(e) => setForm({ ...form, pickup_address: e.target.value })}
            placeholder="House no, street, area, city, pincode"
            className="w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500 resize-none" />
        </div>

        <div>
          <label className="block text-sm font-semibold text-slate-700 mb-1">Preferred Pickup Time (optional)</label>
          <input type="datetime-local" value={form.pickup_slot}
            onChange={(e) => setForm({ ...form, pickup_slot: e.target.value })}
            className="w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />
        </div>

        <button type="submit" disabled={submitting}
          className="w-full rounded-2xl bg-teal-600 text-white py-3.5 font-bold text-base hover:bg-teal-700 disabled:opacity-50 transition-all hover:shadow-md">
          {submitting ? (
            <span className="flex items-center justify-center gap-2">
              <span className="animate-spin">⏳</span> Submitting...
            </span>
          ) : "Request Free Pickup →"}
        </button>
      </form>

      <div className="mt-4 rounded-2xl bg-slate-50 border border-slate-200 p-4">
        <p className="text-xs font-semibold text-slate-600 mb-2">We accept:</p>
        <div className="flex flex-wrap gap-2">
          {["Valid medicines", "Expired medicines", "Partial strips", "Sealed boxes", "Syrups"].map(t => (
            <span key={t} className="rounded-full bg-white border border-slate-200 text-xs px-3 py-1 text-slate-600">✓ {t}</span>
          ))}
        </div>
      </div>
    </div>
  );
};

export default DonateMedicines;
