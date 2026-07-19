import { useEffect, useState } from "react";
import { api, type Health } from "../api/client.ts";

export default function StatusPulse() {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    const check = () => api.getHealth().then(setHealth).catch(() => {});
    check();
    const id = setInterval(check, 30000);
    return () => clearInterval(id);
  }, []);

  if (!health) return null;

  const color = !health.db_ok
    ? "bg-red-500"
    : !health.session_valid
      ? "bg-yellow-500"
      : "bg-emerald-500";

  const label = !health.db_ok
    ? "DB Error"
    : !health.session_valid
      ? "Session Expired"
      : "System OK";

  return (
    <div className="flex items-center gap-2 text-xs text-anchor-sand/70">
      {health.pending_posts > 0 && (
        <span className="bg-anchor-aqua/20 text-anchor-aqua px-2 py-0.5 rounded-full">
          {health.pending_posts} queued
        </span>
      )}
      <span className={`w-2 h-2 rounded-full ${color} animate-pulse`} />
      <span>{label}</span>
    </div>
  );
}
