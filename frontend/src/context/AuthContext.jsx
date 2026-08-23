import { createContext, useContext, useState, useEffect } from "react";
import { login as apiLogin, register as apiRegister } from "../services/api";

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser]       = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const stored = localStorage.getItem("medreturn_user");
    if (stored) { try { setUser(JSON.parse(stored)); } catch (_) {} }
    setLoading(false);
  }, []);

  const login = async (email, password) => {
    const res  = await apiLogin({ email, password });
    const data = res.data;
    localStorage.setItem("medreturn_token", data.access_token);
    localStorage.setItem("medreturn_user",  JSON.stringify(data));
    setUser(data);
    return data;
  };

  const register = async (payload) => {
    const res  = await apiRegister(payload);
    const data = res.data;
    localStorage.setItem("medreturn_token", data.access_token);
    localStorage.setItem("medreturn_user",  JSON.stringify(data));
    setUser(data);
    return data;
  };

  const logout = () => {
    localStorage.removeItem("medreturn_token");
    localStorage.removeItem("medreturn_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
