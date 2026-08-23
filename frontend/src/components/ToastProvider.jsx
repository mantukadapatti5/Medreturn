import { createContext, useContext, useState, useCallback } from "react";

const ToastContext = createContext(null);

const STYLES = {
  success: { bg: "bg-emerald-600", icon: "✅" },
  error:   { bg: "bg-red-600",     icon: "❌" },
  info:    { bg: "bg-sky-600",     icon: "ℹ️" },
  live:    { bg: "bg-purple-600",  icon: "⚡" },
};

export const ToastProvider = ({ children }) => {
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((message, type = "success") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3500);
  }, []);

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      {/* Toast stack — top-right corner */}
      <div className="fixed top-4 right-4 z-[9999] space-y-2 w-80 pointer-events-none">
        {toasts.map((t) => {
          const sty = STYLES[t.type] || STYLES.info;
          return (
            <div key={t.id}
              className={`${sty.bg} text-white rounded-2xl px-4 py-3 shadow-xl flex items-center gap-3 pointer-events-auto
                transform transition-all duration-300 ease-out`}>
              <span className="text-lg shrink-0">{sty.icon}</span>
              <span className="text-sm font-medium leading-snug">{t.message}</span>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => useContext(ToastContext);
