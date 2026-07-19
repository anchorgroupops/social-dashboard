import { useEffect, useState } from "react";
import { api, type Health } from "../api/client.ts";

export default function Settings() {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.getHealth().then(setHealth).catch(() => {});
  }, []);

  return (
    <div className="max-w-2xl">
      <h2 className="text-2xl font-heading text-white mb-6">Settings</h2>

      {/* System Health */}
      <section className="bg-anchor-dark-light border border-anchor-teal/20 rounded-xl p-6 mb-6">
        <h3 className="text-sm font-medium text-white mb-4 uppercase tracking-wider">System Health</h3>
        {health ? (
          <div className="space-y-3">
            <HealthRow
              label="Database"
              ok={health.db_ok}
              detail={health.db_ok ? "Connected" : "Error"}
            />
            <HealthRow
              label="Facebook Session"
              ok={health.session_valid}
              detail={health.session_valid ? "Active" : "Expired — run setup script"}
            />
            <HealthRow
              label="Last Scrape"
              ok={!!health.last_scrape}
              detail={
                health.last_scrape
                  ? new Date(health.last_scrape).toLocaleString()
                  : "Never"
              }
            />
            <div className="flex items-center justify-between py-2">
              <span className="text-sm text-anchor-sand/70">Queued Posts</span>
              <span className="text-sm text-anchor-aqua font-medium">{health.pending_posts}</span>
            </div>
          </div>
        ) : (
          <p className="text-sm text-anchor-sand/40">Loading...</p>
        )}
      </section>

      {/* Manual Actions */}
      <section className="bg-anchor-dark-light border border-anchor-teal/20 rounded-xl p-6 mb-6">
        <h3 className="text-sm font-medium text-white mb-4 uppercase tracking-wider">Manual Actions</h3>
        <div className="flex gap-3">
          <ActionButton
            label="Run Scraper Now"
            onClick={() => api.triggerScrape()}
          />
          <ActionButton
            label="Generate Drafts Now"
            onClick={() => api.triggerGeneration()}
          />
        </div>
      </section>

      {/* Configuration Info */}
      <section className="bg-anchor-dark-light border border-anchor-teal/20 rounded-xl p-6">
        <h3 className="text-sm font-medium text-white mb-4 uppercase tracking-wider">Configuration</h3>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-anchor-sand/60">Source Mode</span>
            <span className="text-anchor-sand">Auto (from Following list)</span>
          </div>
          <div className="flex justify-between">
            <span className="text-anchor-sand/60">Following URL</span>
            <a
              href="https://www.facebook.com/AnchorGrouplpt/following"
              target="_blank"
              rel="noopener noreferrer"
              className="text-anchor-aqua hover:underline"
            >
              AnchorGrouplpt/following
            </a>
          </div>
          <div className="flex justify-between">
            <span className="text-anchor-sand/60">Scrape Schedule</span>
            <span className="text-anchor-sand">Daily at 7:00 AM ET</span>
          </div>
          <div className="flex justify-between">
            <span className="text-anchor-sand/60">Draft Schedule</span>
            <span className="text-anchor-sand">Daily at 7:30 AM ET</span>
          </div>
          <div className="flex justify-between">
            <span className="text-anchor-sand/60">Postiz Bridge</span>
            <span className="text-anchor-sand/40">Disabled (dry-run)</span>
          </div>
          <p className="text-xs text-anchor-sand/30 pt-2 border-t border-anchor-teal/10">
            Edit .env and data/source_urls.json to change configuration. Restart server after changes.
          </p>
        </div>
      </section>
    </div>
  );
}

function HealthRow({ label, ok, detail }: { label: string; ok: boolean; detail: string }) {
  return (
    <div className="flex items-center justify-between py-2">
      <span className="text-sm text-anchor-sand/70">{label}</span>
      <div className="flex items-center gap-2">
        <span className={`w-2 h-2 rounded-full ${ok ? "bg-emerald-500" : "bg-red-500"}`} />
        <span className={`text-sm ${ok ? "text-anchor-sand" : "text-red-400"}`}>{detail}</span>
      </div>
    </div>
  );
}

function ActionButton({ label, onClick }: { label: string; onClick: () => Promise<unknown> }) {
  const [running, setRunning] = useState(false);
  const [done, setDone] = useState(false);

  async function handle() {
    setRunning(true);
    setDone(false);
    try {
      await onClick();
      setDone(true);
      setTimeout(() => setDone(false), 5000);
    } finally {
      setRunning(false);
    }
  }

  return (
    <button
      onClick={handle}
      disabled={running}
      className="px-4 py-2 bg-anchor-teal text-white rounded-lg text-sm hover:bg-anchor-teal-light disabled:opacity-50"
    >
      {running ? "Running..." : done ? "Started!" : label}
    </button>
  );
}
