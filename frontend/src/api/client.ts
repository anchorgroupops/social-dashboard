const BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

// -- Types --

export interface Discovery {
  id: number;
  source_url: string;
  post_url: string;
  post_text: string | null;
  image_urls: string | null;
  page_name: string | null;
  page_link: string | null;
  scraped_at: string;
  status: string;
}

export interface Draft {
  id: number;
  discovery_id: number;
  vibe: string;
  generated_text: string;
  model_used: string;
  created_at: string;
  edited_text: string | null;
  status: string;
}

export interface DiscoveryWithDrafts extends Discovery {
  drafts: Draft[];
}

export interface ScheduledPost {
  id: number;
  draft_id: number;
  platform: string;
  scheduled_time: string;
  image_urls: string | null;
  final_text: string;
  status: string;
  sent_at: string | null;
  error_message: string | null;
  created_at: string;
}

export interface Health {
  status: string;
  db_ok: boolean;
  session_valid: boolean;
  last_scrape: string | null;
  pending_posts: number;
}

// -- API calls --

export const api = {
  // Discovery
  listDiscoveries: (params?: string) =>
    request<Discovery[]>(`/discovery${params ? `?${params}` : ""}`),

  getDiscovery: (id: number) =>
    request<DiscoveryWithDrafts>(`/discovery/${id}`),

  dismissDiscovery: (id: number) =>
    request<Discovery>(`/discovery/${id}?status=dismissed`, { method: "PATCH" }),

  triggerScrape: () =>
    request<{ message: string }>("/discovery/scrape", { method: "POST" }),

  // Drafts
  listDrafts: (params?: string) =>
    request<Draft[]>(`/drafts${params ? `?${params}` : ""}`),

  updateDraft: (id: number, data: { edited_text?: string; status?: string }) =>
    request<Draft>(`/drafts/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  triggerGeneration: () =>
    request<{ message: string }>("/drafts/generate", { method: "POST" }),

  regenerateDraft: (id: number) =>
    request<{ message: string }>(`/drafts/${id}/regenerate`, { method: "POST" }),

  // Scheduled
  listScheduled: (params?: string) =>
    request<ScheduledPost[]>(`/scheduled${params ? `?${params}` : ""}`),

  createScheduled: (data: {
    draft_id: number;
    platform: string;
    scheduled_time: string;
    image_urls?: string;
  }) =>
    request<ScheduledPost>("/scheduled", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  cancelScheduled: (id: number) =>
    request<ScheduledPost>(`/scheduled/${id}?status=cancelled`, { method: "PATCH" }),

  retryScheduled: (id: number) =>
    request<ScheduledPost>(`/scheduled/${id}/retry`, { method: "POST" }),

  // Health
  getHealth: () => request<Health>("/health"),
};
