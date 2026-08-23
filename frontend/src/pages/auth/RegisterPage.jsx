import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../components/ToastProvider";

const ROLE_REDIRECTS = {
  citizen: "/citizen/dashboard",
  agent:   "/agent/dashboard",
  sorter:  "/sorter/dashboard",
  ngo:     "/ngo/dashboard",
};

const ROLE_INFO = {
  citizen: { label: "Citizen",          desc: "I have unused medicines at home to donate",   icon: "🏠" },
  ngo:     { label: "NGO / Clinic",     desc: "We need medicines for underserved patients",  icon: "🏥" },
  agent:   { label: "Pickup Agent",     desc: "I can collect medicines from homes",          icon: "🚗" },
  sorter:  { label: "Sorting Staff",    desc: "I work at a medicine collection centre",      icon: "🔬" },
};

const RegisterPage = () => {
  const { register }  = useAuth();
  const navigate      = useNavigate();
  const { showToast } = useToast();
  const [form, setForm] = useState({
    name: "", email: "", password: "", phone: "",
    role: "citizen", address: "", pincode: "",
  });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name || !form.email || !form.password) {
      showToast("Please fill in all required fields.", "error");
      return;
    }
    setLoading(true);
    try {
      const data = await register(form);
      showToast(`Account created! Welcome, ${data.name} 🎉`, "success");
      navigate(ROLE_REDIRECTS[data.role] || "/");
    } catch (err) {
      showToast(err.response?.data?.detail || "Registration failed.", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-teal-50 to-slate-100 px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="text-4xl mb-2">💊</div>
          <h1 className="text-2xl font-bold text-teal-700">Join MedReturn</h1>
          <p className="text-sm text-slate-500 mt-1">Choose your role and start making a difference.</p>
        </div>

        <form onSubmit={handleSubmit}
          className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">

          {/* Role selector */}
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">I am a...</label>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(ROLE_INFO).map(([key, info]) => (
                <button key={key} type="button"
                  onClick={() => setForm({ ...form, role: key })}
                  className={`rounded-xl border p-3 text-left transition-all ${
                    form.role === key
                      ? "border-teal-400 bg-teal-50 shadow-sm"
                      : "border-slate-200 hover:border-slate-300"
                  }`}>
                  <p className="text-lg">{info.icon}</p>
                  <p className="text-xs font-bold text-slate-700 mt-1">{info.label}</p>
                  <p className="text-xs text-slate-400 mt-0.5 leading-tight">{info.desc}</p>
                </button>
              ))}
            </div>
          </div>

          <input placeholder="Full name *" value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} required
            className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />

          <input type="email" placeholder="Email *" value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })} required
            className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />

          <input type="password" placeholder="Password *" value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })} required
            className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />

          <input placeholder="Phone number" value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />

          {form.role === "citizen" && (
            <input placeholder="Home address" value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />
          )}

          <button type="submit" disabled={loading}
            className="w-full rounded-xl bg-teal-600 text-white py-3 font-bold hover:bg-teal-700 disabled:opacity-50 transition-all hover:shadow-md">
            {loading
              ? <span className="flex items-center justify-center gap-2"><span className="animate-spin">⏳</span> Creating...</span>
              : "Create Account →"}
          </button>
        </form>

        <p className="text-center text-sm text-slate-500 mt-4">
          Already have an account?{" "}
          <Link to="/login" className="text-teal-600 font-semibold hover:underline">Login</Link>
        </p>
      </div>
    </div>
  );
};

export default RegisterPage;
