import { useState } from "react";
import { api, type Draft } from "../api/client.ts";

interface Props {
  draft: Draft;
  onSchedule: () => void;
  onRefresh: () => void;
}

export default function DraftEditor({ draft, onSchedule, onRefresh }: Props) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(draft.edited_text || draft.generated_text);
  const [saving, setSaving] = useState(false);

  const displayText = draft.edited_text || draft.generated_text;
  const isApproved = draft.status === "approved";
  const isRejected = draft.status === "rejected";

  async function save() {
    setSaving(true);
    try {
      await api.updateDraft(draft.id, { edited_text: text });
      setEditing(false);
      onRefresh();
    } finally {
      setSaving(false);
    }
  }

  async function reject() {
    await api.updateDraft(draft.id, { status: "rejected" });
    onRefresh();
  }

  async function regenerate() {
    await api.regenerateDraft(draft.id);
    onRefresh();
  }

  return (
    <div>
      {/* Status badge */}
      {(isApproved || isRejected) && (
        <span
          className={`inline-block mb-2 text-xs px-2 py-0.5 rounded-full ${
            isApproved
              ? "bg-emerald-500/20 text-emerald-400"
              : "bg-red-500/20 text-red-400"
          }`}
        >
          {isApproved ? "Approved" : "Rejected"}
        </span>
      )}

      {/* Text area */}
      {editing ? (
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={6}
          className="w-full bg-anchor-dark border border-anchor-teal/40 rounded-lg p-3 text-sm text-anchor-sand focus:outline-none focus:border-anchor-aqua resize-none"
        />
      ) : (
        <p className="text-sm text-anchor-sand/90 leading-relaxed whitespace-pre-wrap line-clamp-[10]">
          {displayText}
        </p>
      )}

      {/* Actions */}
      <div className="flex gap-2 mt-3 flex-wrap">
        {editing ? (
          <>
            <button
              onClick={save}
              disabled={saving}
              className="px-3 py-1.5 bg-anchor-aqua text-anchor-dark rounded-lg text-xs font-medium hover:bg-anchor-aqua/80 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save"}
            </button>
            <button
              onClick={() => {
                setText(displayText);
                setEditing(false);
              }}
              className="px-3 py-1.5 bg-anchor-teal/30 text-anchor-sand rounded-lg text-xs hover:bg-anchor-teal/50"
            >
              Cancel
            </button>
          </>
        ) : (
          <>
            {!isApproved && (
              <button
                onClick={onSchedule}
                className="px-3 py-1.5 bg-anchor-aqua text-anchor-dark rounded-lg text-xs font-medium hover:bg-anchor-aqua/80"
              >
                Approve & Schedule
              </button>
            )}
            <button
              onClick={() => setEditing(true)}
              className="px-3 py-1.5 bg-anchor-teal/30 text-anchor-sand rounded-lg text-xs hover:bg-anchor-teal/50"
            >
              Edit
            </button>
            {!isApproved && (
              <button
                onClick={reject}
                className="px-3 py-1.5 bg-red-900/30 text-red-400 rounded-lg text-xs hover:bg-red-900/50"
              >
                Reject
              </button>
            )}
            <button
              onClick={regenerate}
              className="px-3 py-1.5 bg-anchor-teal/30 text-anchor-sand/60 rounded-lg text-xs hover:bg-anchor-teal/50"
            >
              Regenerate
            </button>
          </>
        )}
      </div>
    </div>
  );
}
