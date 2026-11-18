import { apiRequest } from "../../../lib/api/client";

export type ComprehensionStageType =
  "confused" | "grasping_basics" | "probing_mechanisms" | "ready_for_evaluation";

export interface PillarVerdict {
  pillar_index: number;
  pillar_name: string;
  status: "mastered" | "partial" | "missed";
  reason: string;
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

export interface TeachingSession {
  id: string;
  source_id: string;
  source_title?: string;
  domain?: string;
  status: string;
  comprehension_stage: ComprehensionStageType;
  overall_score: number | null;
  xp_awarded?: number;
  covered_pillars_count?: number;
  total_pillars?: number;
  created_at: string;
  updated_at: string;
}

export interface TeachingSessionDetail extends TeachingSession {
  source_title: string;
  domain: string;
  turns: SessionTurn[];
  accuracy_score: number | null;
  clarity_score: number | null;
  jargon_simplicity_score: number | null;
  completeness_score: number | null;
  covered_points: string[];
  missed_points: string[];
  feedback_summary: string | null;
  xp_awarded: number;
  evaluated_at: string | null;
  covered_pillars_count?: number;
  total_pillars?: number;
  pillar_verdicts?: PillarVerdict[];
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
}

export interface UserProfileResponse {
  owner_subject: string;
  xp: number;
  student_level: number;
  streak_days: number;
  sessions_completed: number;
  concepts_mastered: number;
  xp_to_next_level: number;
}

export interface SessionEvaluationResponse {
  session_id: string;
  source_id: string;
  status: string;
  mastered: boolean;
  accuracy_score: number;
  clarity_score: number;
  jargon_simplicity_score: number;
  completeness_score: number;
  overall_score: number;
  covered_points: string[];
  missed_points: string[];
  feedback_summary: string;
  xp_awarded: number;
  evaluated_at: string;
  user_profile: UserProfileResponse;
  covered_pillars_count: number;
  total_pillars: number;
  newly_mastered_pillars_count: number;
  pillar_verdicts: PillarVerdict[];
}

export function createSession(token: string, sourceId: string): Promise<TeachingSessionDetail> {
  return apiRequest<TeachingSessionDetail>(token, "/sessions", {
    method: "POST",
    body: JSON.stringify({ source_id: sourceId }),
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

export function getUserProfile(token: string): Promise<UserProfileResponse> {
  return apiRequest<UserProfileResponse>(token, "/sessions/profile");
}

export function evaluateSession(
  token: string,
  sessionId: string,
): Promise<SessionEvaluationResponse> {
  return apiRequest<SessionEvaluationResponse>(token, `/sessions/${sessionId}/evaluate`, {
    method: "POST",
  });
}
