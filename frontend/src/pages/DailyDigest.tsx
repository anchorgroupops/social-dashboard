import { useEffect, useState, useCallback } from "react";
import { api, type DiscoveryWithDrafts } from "../api/client.ts";
import DigestCard from "../components/DigestCard.tsx";

export default function DailyDigest() {
  const [items, setItems] = useState<DiscoveryWithDrafts[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("");
  const [scraping, setScraping] = useState(false);
  const [generating, setGenerating] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const discoveries = await api.listDiscoveries(filter ? `status=${filter}` : "");
      // Load drafts for each discovery
      const withDrafts = await Promise.all(
        discoveries.map((d) => api.getDiscovery(d.id))
      );
      setItems(withDrafts);
    } catch (err) {
      console.error("Failed to load discoveries:", err);
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  async function handleScrape() {
    setScraping(true);
    try {
      await api.triggerScrape();
      // Poll for completion
      setTimeout(load, 10000);
    } finally {
      setTimeout(() => setScraping(false), 10000);
    }
  }

  async function handleGenerate() {
    setGenerating(true);
    try {
      await api.triggerGeneration();
      setTimeout(load, 15000);
    } finally {
      setTimeout(() => setGenerating(false), 15000);
    }
  }

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-heading text-white">Daily Digest</h2>
          <p className="text-sm text-anchor-sand/50 mt-1">
            {items.length} items scraped
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleScrape}
            disabled={scraping}
            className="px-4 py-2 bg-anchor-teal text-white rounded-lg text-sm hover:bg-anchor-teal-light disabled:opacity-50"
          >
            {scraping ? "Scraping..." : "Run Scraper"}
          </button>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="px-4 py-2 bg-anchor-aqua text-anchor-dark rounded-lg text-sm font-medium hover:bg-anchor-aqua/80 disabled:opacity-50"
          >
            {generating ? "Generating..." : "Generate Drafts"}
          </button>
        </div>
      </div>

      {/* Filter bar */}
      <div className="flex gap-2 mb-6">
        {["", "new", "drafted", "dismissed"].map((f) => (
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

      {/* Cards */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="w-6 h-6 border-2 border-anchor-aqua border-t-transparent rounded-full animate-spin" />
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-20">
          <p className="text-anchor-sand/40 text-lg">No content yet</p>
          <p className="text-anchor-sand/30 text-sm mt-2">
            Run the scraper to discover shareable content
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <DigestCard key={item.id} item={item} onRefresh={load} />
          ))}
        </div>
      )}
    </div>
  );
}
