import { useState } from "react";
import { api, type Draft } from "../api/client.ts";

const PLATFORMS = [
  { id: "facebook", label: "Facebook" },
  { id: "instagram", label: "Instagram" },
  { id: "linkedin", label: "LinkedIn" },
];

interface Props {
  draft: Draft;
  imageUrls: string | null;
  onClose: () => void;
  onScheduled: () => void;
}

export default function SchedulePicker({ draft, imageUrls, onClose, onScheduled }: Props) {
  const now = new Date();
  now.setMinutes(now.getMinutes() + 30);
  const defaultTime = now.toISOString().slice(0, 16);

  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>(["facebook"]);
  const [scheduledTime, setScheduledTime] = useState(defaultTime);
  const [submitting, setSubmitting] = useState(false);

  function togglePlatform(id: string) {
    setSelectedPlatforms((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]
    );
  }

  async function submit() {
    if (selectedPlatforms.length === 0) return;
    setSubmitting(true);
    try {
      for (const platform of selectedPlatforms) {
        await api.createScheduled({
          draft_id: draft.id,
          platform,
          scheduled_time: new Date(scheduledTime).toISOString(),
          image_urls: imageUrls || undefined,
        });
      }
      onScheduled();
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-anchor-dark-light border border-anchor-teal/30 rounded-xl p-6 w-full max-w-md">
        <h3 className="text-lg font-heading text-white mb-4">Schedule Post</h3>

        {/* Platform checkboxes */}
        <div className="mb-4">
          <label className="text-xs text-anchor-sand/60 uppercase tracking-wider mb-2 block">
            Platforms
          </label>
          <div className="flex gap-2">
            {PLATFORMS.map((p) => (
              <button
                key={p.id}
                onClick={() => togglePlatform(p.id)}
                className={`px-4 py-2 rounded-lg text-sm transition-colors ${
                  selectedPlatforms.includes(p.id)
                    ? "bg-anchor-aqua text-anchor-dark font-medium"
                    : "bg-anchor-teal/30 text-anchor-sand/60 hover:text-white"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        {/* Date/time picker */}
        <div className="mb-6">
          <label className="text-xs text-anchor-sand/60 uppercase tracking-wider mb-2 block">
            Schedule Time
          </label>
          <input
            type="datetime-local"
            value={scheduledTime}
            onChange={(e) => setScheduledTime(e.target.value)}
            className="w-full bg-anchor-dark border border-anchor-teal/40 rounded-lg p-3 text-sm text-anchor-sand focus:outline-none focus:border-anchor-aqua"
          />
        </div>

        {/* Preview */}
        <div className="mb-4 bg-anchor-dark/50 rounded-lg p-3 max-h-32 overflow-y-auto">
          <p className="text-xs text-anchor-sand/70 whitespace-pre-wrap">
            {(draft.edited_text || draft.generated_text).slice(0, 200)}...
          </p>
        </div>

        {/* Actions */}
        <div className="flex justify-end gap-2">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-anchor-teal/30 text-anchor-sand rounded-lg text-sm hover:bg-anchor-teal/50"
          >
            Cancel
          </button>
          <button
            onClick={submit}
            disabled={submitting || selectedPlatforms.length === 0}
            className="px-4 py-2 bg-anchor-aqua text-anchor-dark rounded-lg text-sm font-medium hover:bg-anchor-aqua/80 disabled:opacity-50"
          >
            {submitting ? "Scheduling..." : `Schedule (${selectedPlatforms.length})`}
          </button>
        </div>
      </div>
    </div>
  );
}
