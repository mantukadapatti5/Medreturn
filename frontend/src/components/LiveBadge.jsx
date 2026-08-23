const LiveBadge = ({ pulse, lastUpdated, label = "Live" }) => (
  <div className="flex items-center gap-2">
    <span className="relative flex h-2.5 w-2.5">
      <span className={`absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75 ${pulse ? "animate-ping" : ""}`} />
      <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
    </span>
    <span className="text-xs font-semibold text-emerald-700">{label}</span>
    {lastUpdated && (
      <span className="text-xs text-slate-400">
        · {lastUpdated.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
      </span>
    )}
  </div>
);

export default LiveBadge;
