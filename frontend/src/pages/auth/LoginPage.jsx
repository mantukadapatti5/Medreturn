import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../components/ToastProvider";

const ROLE_REDIRECTS = {
  citizen: "/citizen/dashboard",
  agent:   "/agent/dashboard",
  sorter:  "/sorter/dashboard",
  ngo:     "/ngo/dashboard",
  admin:   "/admin/dashboard",
};

const DEMO_ACCOUNTS = [
  { role: "Citizen", email: "citizen@medreturn.com", password: "citizen@12" },
  { role: "Agent",   email: "agent@medreturn.com",   password: "agent@12"   },
  { role: "Sorter",  email: "sorter@medreturn.com",  password: "sorter@12"  },
  { role: "NGO",     email: "ngo@medreturn.com",     password: "ngo@12"     },
  { role: "Admin",   email: "admin@medreturn.com",   password: "admin@12"   },
];

const LoginPage = () => {
  const { login }     = useAuth();
  const navigate      = useNavigate();
  const { showToast } = useToast();
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading]   = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const data = await login(email, password);
      showToast(`Welcome back, ${data.name}! 👋`, "success");
      navigate(ROLE_REDIRECTS[data.role] || "/");
    } catch (err) {
      showToast(err.response?.data?.detail || "Login failed. Check credentials.", "error");
    } finally {
      setLoading(false);
    }
  };

  const quickLogin = (acc) => {
    setEmail(acc.email);
    setPassword(acc.password);
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-teal-50 to-slate-100 px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="text-5xl mb-3">💊</div>
          <h1 className="text-3xl font-bold text-teal-700">MedReturn</h1>
          <p className="mt-1 text-slate-500 text-sm leading-relaxed">
            Medicines don't expire in our system —<br />they reach someone who needs them.
          </p>
        </div>

        <form onSubmit={handleSubmit}
          className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">Email</label>
            <input type="email" value={email}
              onChange={(e) => setEmail(e.target.value)} required
              placeholder="you@example.com"
              className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />
          </div>
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">Password</label>
            <input type="password" value={password}
              onChange={(e) => setPassword(e.target.value)} required
              placeholder="••••••••"
              className="w-full rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500" />
          </div>
          <button type="submit" disabled={loading}
            className="w-full rounded-xl bg-teal-600 text-white py-3 font-bold hover:bg-teal-700 disabled:opacity-50 transition-all hover:shadow-md">
            {loading
              ? <span className="flex items-center justify-center gap-2"><span className="animate-spin">⏳</span> Logging in...</span>
              : "Login →"}
          </button>
        </form>

        <p className="text-center text-sm text-slate-500 mt-4">
          New here?{" "}
          <Link to="/register" className="text-teal-600 font-semibold hover:underline">Create account</Link>
        </p>

        {/* One-click demo logins */}
        <div className="mt-5 rounded-2xl bg-white border border-slate-200 p-4 shadow-sm">
          <p className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-3">
            Demo accounts — click to fill
          </p>
          <div className="space-y-1.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button key={acc.role} type="button"
                onClick={() => quickLogin(acc)}
                className={`w-full text-left rounded-xl px-3 py-2 text-xs transition-colors hover:bg-teal-50 border ${
                  email === acc.email ? "bg-teal-50 border-teal-200" : "border-transparent"
                }`}>
                <span className="font-bold text-slate-700 w-16 inline-block">{acc.role}</span>
                <span className="text-slate-400">{acc.email}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
