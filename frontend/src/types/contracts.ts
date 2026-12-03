// Mirrors backend/app/schemas (docs/api-contracts.md). Keep in sync; version changes.
export interface Founder {
  id: number; name: string; role: string | null; linkedin_url: string | null; company_id: number | null;
  location: string | null; source: string; source_reference: string | null; dedupe_key: string;
  review_status: "pending" | "approved" | "rejected"; tags: string[]; notes: string | null;
  created_at: string; updated_at: string;
}
export interface TalkingPoint { text: string; evidence_snippet: string; source_ref: string }
export interface ProspectAnalysis {
  id: number; founder_id: number; summary: string; relevance_rationale: string;
  talking_points: TalkingPoint[]; relevance_score: number; confidence: number; model_prompt_version: string;
}
export interface MessageDraft {
  id: number; founder_id: number; campaign_id: number | null; body: string; variant: string;
  rationale: string | null; grounding_check_status: "pending" | "passed" | "failed";
  approval_status: "draft" | "approved" | "rejected" | "sent"; prompt_version: string;
}
export interface Campaign {
  id: number; name: string; status: "draft" | "approval" | "active" | "paused" | "completed";
  audience_rules: Record<string, unknown>; sequence: unknown[]; limits: { daily?: number; total?: number };
  co_founder_guard_policy: "warn" | "block"; approval_state: string;
}
export interface DispatchQueueItem {
  draft_id: number; founder_id: number; founder_name: string; linkedin_url: string | null; body: string; warnings: string[];
}
export interface Activity {
  id: number; founder_id: number; campaign_id: number | null; event_type: string; timestamp: string;
  channel: string; dispatch_mode: "authorized_api" | "human_assisted" | null; send_status: string | null;
  message_reference: number | null; opt_out_state: boolean;
}
