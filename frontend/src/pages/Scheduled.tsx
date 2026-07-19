import { useEffect, useState, useCallback } from "react";
import { api, type ScheduledPost } from "../api/client.ts";

const STATUS_STYLES: Record<string, string> = {
  queued: "bg-anchor-aqua/20 text-anchor-aqua",
  sent: "bg-emerald-500/20 text-emerald-400",
  failed: "bg-red-500/20 text-red-400",
  cancelled: "bg-anchor-sand/10 text-anchor-sand/40",
};

const PLATFORM_ICONS: Record<string, string> = {
  facebook: "📘",
  instagram: "📸",
  linkedin: "💼",
};

export default function Scheduled() {
  const [posts, setPosts] = useState<ScheduledPost[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listScheduled(filter ? `status=${filter}` : "");
      setPosts(data);
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  async function cancel(id: number) {
    await api.cancelScheduled(id);
    load();
  }

  async function retry(id: number) {
    await api.retryScheduled(id);
    load();
  }

  function formatTime(iso: string) {
    return new Date(iso).toLocaleString("en-US", {
      month: "short", day: "numeric",
      hour: "numeric", minute: "2-digit",
    });
  }

  return (
    <div>
      <h2 className="text-2xl font-heading text-white mb-1">Scheduled Queue</h2>
      <p className="text-sm text-anchor-sand/50 mb-6">{posts.length} posts</p>

      {/* Filter */}
      <div className="flex gap-2 mb-6">
        {["", "queued", "sent", "failed", "cancelled"].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded-lg text-xs transition-colors ${
              filter === f
                ? "bg-anchor-aqua text-anchor-dark font-medium"
                : "bg-anchor-teal/20 text-anchor-sand/60 hover:text-white"
            }`}
          >
            {f || "All"}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <div className="w-6 h-6 border-2 border-anchor-aqua border-t-transparent rounded-full animate-spin" />
        </div>
      ) : posts.length === 0 ? (
        <div className="text-center py-20">
          <p className="text-anchor-sand/40 text-lg">No scheduled posts</p>
          <p className="text-anchor-sand/30 text-sm mt-2">
            Approve drafts from the Daily Digest to schedule them
          </p>
        </div>
      ) : (
        <div className="bg-anchor-dark-light border border-anchor-teal/20 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-anchor-teal/20 text-anchor-sand/50 text-xs uppercase tracking-wider">
                <th className="text-left p-4">Platform</th>
                <th className="text-left p-4">Preview</th>
                <th className="text-left p-4">Scheduled</th>
                <th className="text-left p-4">Status</th>
                <th className="text-right p-4">Actions</th>
              </tr>
            </thead>
            <tbody>
              {posts.map((post) => (
                <tr key={post.id} className="border-b border-anchor-teal/10 hover:bg-anchor-teal/5">
                  <td className="p-4">
                    <span className="text-lg">{PLATFORM_ICONS[post.platform] || "📱"}</span>
                    <span className="ml-2 text-anchor-sand/70 capitalize">{post.platform}</span>
                  </td>
                  <td className="p-4 max-w-xs">
                    <p className="text-anchor-sand/80 truncate">{post.final_text}</p>
                  </td>
                  <td className="p-4 text-anchor-sand/60 whitespace-nowrap">
                    {formatTime(post.scheduled_time)}
                  </td>
                  <td className="p-4">
                    <span className={`px-2 py-0.5 rounded-full text-xs ${STATUS_STYLES[post.status] || ""}`}>
                      {post.status}
                    </span>
                    {post.error_message && (
                      <p className="text-xs text-red-400/70 mt-1 truncate max-w-48" title={post.error_message}>
                        {post.error_message}
                      </p>
                    )}
                  </td>
                  <td className="p-4 text-right">
                    {post.status === "queued" && (
                      <button
                        onClick={() => cancel(post.id)}
                        className="px-3 py-1 bg-red-900/30 text-red-400 rounded-lg text-xs hover:bg-red-900/50"
                      >
                        Cancel
                      </button>
                    )}
                    {post.status === "failed" && (
                      <button
                        onClick={() => retry(post.id)}
                        className="px-3 py-1 bg-anchor-aqua/20 text-anchor-aqua rounded-lg text-xs hover:bg-anchor-aqua/30"
                      >
                        Retry
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
