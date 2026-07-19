import { useState } from "react";
import type { DiscoveryWithDrafts, Draft } from "../api/client.ts";
import DraftEditor from "./DraftEditor.tsx";
import SchedulePicker from "./SchedulePicker.tsx";

const VIBE_LABELS: Record<string, string> = {
  fb_feed: "FB Feed",
  ig_story: "IG Story",
  professional: "Professional",
};

const VIBE_ORDER = ["fb_feed", "ig_story", "professional"];

interface Props {
  item: DiscoveryWithDrafts;
  onRefresh: () => void;
}

export default function DigestCard({ item, onRefresh }: Props) {
  const [activeVibe, setActiveVibe] = useState("fb_feed");
  const [scheduling, setScheduling] = useState<Draft | null>(null);

  const images: string[] = item.image_urls ? JSON.parse(item.image_urls) : [];
  const activeDraft = item.drafts.find((d) => d.vibe === activeVibe);

  return (
    <div className="bg-anchor-dark-light border border-anchor-teal/20 rounded-xl overflow-hidden">
      <div className="grid grid-cols-1 lg:grid-cols-2 divide-y lg:divide-y-0 lg:divide-x divide-anchor-teal/20">
        {/* Left: Original Content */}
        <div className="p-5">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-xs bg-anchor-teal/30 text-anchor-aqua px-2 py-0.5 rounded-full">
              Original
            </span>
            {item.page_name && (
              <span className="text-xs text-anchor-sand/50">{item.page_name}</span>
            )}
          </div>
          <p className="text-sm text-anchor-sand/90 leading-relaxed whitespace-pre-wrap line-clamp-[12]">
            {item.post_text || "No text content"}
          </p>
          {images.length > 0 && (
            <div className="mt-3 flex gap-2 overflow-x-auto">
              {images.slice(0, 3).map((url, i) => (
                <img
                  key={i}
                  src={url}
                  alt=""
                  className="w-20 h-20 rounded-lg object-cover border border-anchor-teal/20"
                />
              ))}
            </div>
          )}
          <a
            href={item.post_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-block mt-3 text-xs text-anchor-aqua hover:underline"
          >
            View original post
          </a>
        </div>

        {/* Right: AI Drafts */}
        <div className="p-5">
          {/* Vibe tabs */}
          <div className="flex gap-1 mb-4">
            {VIBE_ORDER.map((vibe) => {
              const draft = item.drafts.find((d) => d.vibe === vibe);
              return (
                <button
                  key={vibe}
                  onClick={() => setActiveVibe(vibe)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    activeVibe === vibe
                      ? "bg-anchor-aqua text-anchor-dark"
                      : "bg-anchor-teal/30 text-anchor-sand/70 hover:text-white"
                  } ${!draft ? "opacity-40" : ""}`}
                >
                  {VIBE_LABELS[vibe]}
                </button>
              );
            })}
          </div>

          {/* Draft content */}
          {activeDraft ? (
            <DraftEditor
              draft={activeDraft}
              onSchedule={() => setScheduling(activeDraft)}
              onRefresh={onRefresh}
            />
          ) : (
            <p className="text-sm text-anchor-sand/40 italic">
              No draft generated for this vibe yet.
            </p>
          )}
        </div>
      </div>

      {/* Schedule modal */}
      {scheduling && (
        <SchedulePicker
          draft={scheduling}
          imageUrls={item.image_urls}
          onClose={() => setScheduling(null)}
          onScheduled={() => {
            setScheduling(null);
            onRefresh();
          }}
        />
      )}
    </div>
  );
}
