import { apiRequest } from "../../../lib/api/client";

export type ComprehensionStageType =
  "confused" | "grasping_basics" | "probing_mechanisms" | "ready_for_evaluation";

export type PillarVerdictStatus = "solid" | "shaky" | "untouched" | "previously_verified";
export type NodeEpistemicStatus = "misaligned" | "forming" | "grounded" | "synthesized";

export interface PillarVerdict {
  pillar_index: number;
  pillar_name: string;
  status: PillarVerdictStatus;
  evidence_quote: string | null;
  gap_note: string;
}

export interface SessionTurn {
  id: string;
  role: "student" | "user";
  content: string;
  flagged_jargon: string[];
  input_mode: "text" | "voice";
  turn_order: number;
  created_at: string;
}

export interface VaultTelemetryResponse {
  owner_subject: string;
  grounded_count: number;
  synthesized_count: number;
  forming_count: number;
  misaligned_count: number;
  total_synapses: number;
  sessions_completed: number;
}

export interface TeachingSession {
  id: string;
  source_id: string;
  source_title?: string;
  domain?: string;
  status: string;
  comprehension_stage: ComprehensionStageType;
  node_status?: NodeEpistemicStatus | null;
  covered_pillars_count?: number;
  total_pillars?: number;
  ready_to_verify?: boolean;
  stress_test_passed?: boolean;
  created_at: string;
  updated_at: string;
}

export interface TeachingSessionDetail extends TeachingSession {
  source_title: string;
  domain: string;
  turns: SessionTurn[];
  covered_pillars_count: number;
  total_pillars: number;
  ready_to_verify: boolean;
  can_continue_in_session: boolean;
  missing_topic_hooks: string[];
  flagged_tension: string | null;
  user_turn_count: number;
  max_user_turns: number;
  node_status: NodeEpistemicStatus | null;
  misconception_caught: string | null;
  unresolved_jargon: string[];
  stress_test_passed: boolean;
  debrief_summary: string | null;
  pillar_verdicts: PillarVerdict[];
  referenced_prior_node_ids: string[];
  evaluated_at: string | null;
}

export interface SessionList {
  items: TeachingSession[];
  pagination: {
    limit: number;
    offset: number;
    has_more: boolean;
  };
}

export interface TurnExchange {
  user_turn: SessionTurn;
  student_turn: SessionTurn;
  comprehension_stage: ComprehensionStageType;
  covered_pillars_count: number;
  total_pillars: number;
  ready_to_verify: boolean;
  missing_topic_hooks: string[];
  flagged_tension: string | null;
  can_continue_in_session: boolean;
  user_turn_count: number;
  max_user_turns: number;
  stress_test_passed: boolean;
}

export interface NudgeResponse {
  student_turn: SessionTurn;
  ready_to_verify: boolean;
  missing_topic_hooks: string[];
  flagged_tension: string | null;
  can_continue_in_session: boolean;
}

export interface SessionEvaluationResponse {
  session_id: string;
  source_id: string;
  status: string;
  node_status: NodeEpistemicStatus;
  grounded: boolean;
  misconception_caught: string | null;
  unresolved_jargon: string[];
  stress_test_passed: boolean;
  debrief_summary: string;
  evaluated_at: string;
  covered_pillars_count: number;
  total_pillars: number;
  newly_verified_pillars_count: number;
  pillar_verdicts: PillarVerdict[];
  referenced_prior_node_ids: string[];
  vault_telemetry: VaultTelemetryResponse;
}

export function createSession(
  token: string,
  sourceId: string,
  options?: { resumeActive?: boolean },
): Promise<TeachingSessionDetail> {
  return apiRequest<TeachingSessionDetail>(token, "/sessions", {
    method: "POST",
    body: JSON.stringify({
      source_id: sourceId,
      resume_active: Boolean(options?.resumeActive),
    }),
  });
}

export function getSession(token: string, sessionId: string): Promise<TeachingSessionDetail> {
  return apiRequest<TeachingSessionDetail>(token, `/sessions/${sessionId}`);
}

export function listSessions(token: string, offset = 0, limit = 20): Promise<SessionList> {
  const query = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  return apiRequest<SessionList>(token, `/sessions?${query.toString()}`);
}

export function submitTurn(
  token: string,
  sessionId: string,
  content: string,
): Promise<TurnExchange> {
  return apiRequest<TurnExchange>(token, `/sessions/${sessionId}/turns`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
}

export function submitVoiceTurn(
  token: string,
  sessionId: string,
  audioBlob: Blob,
  filename = "recording.webm",
): Promise<TurnExchange> {
  const formData = new FormData();
  formData.append("audio", audioBlob, filename);

  return apiRequest<TurnExchange>(token, `/sessions/${sessionId}/voice-turns`, {
    method: "POST",
    body: formData,
  });
}

export function nudgeSession(token: string, sessionId: string): Promise<NudgeResponse> {
  return apiRequest<NudgeResponse>(token, `/sessions/${sessionId}/nudge`, {
    method: "POST",
  });
}

export function getVaultTelemetry(token: string): Promise<VaultTelemetryResponse> {
  return apiRequest<VaultTelemetryResponse>(token, "/sessions/profile");
}

export function evaluateSession(
  token: string,
  sessionId: string,
): Promise<SessionEvaluationResponse> {
  return apiRequest<SessionEvaluationResponse>(token, `/sessions/${sessionId}/evaluate`, {
    method: "POST",
  });
}
