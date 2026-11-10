export type ComprehensionStageType =
  "confused" | "grasping_basics" | "probing_mechanisms" | "ready_for_evaluation";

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
  status: string;
  comprehension_stage: ComprehensionStageType;
  created_at: string;
  updated_at: string;
}

export interface TeachingSessionDetail extends TeachingSession {
  source_title: string;
  domain: string;
  turns: SessionTurn[];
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
}

interface ApiProblemDetails {
  title?: string;
  detail?: string;
  code?: string;
}

async function request<T>(token: string, path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`/api/v1${path}`, {
    ...init,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  const isJson =
    contentType.includes("application/json") || contentType.includes("application/problem+json");
  const payload = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    const errorPayload = payload as ApiProblemDetails;
    const message =
      errorPayload.detail ?? errorPayload.title ?? `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return payload as T;
}

export function createSession(token: string, sourceId: string): Promise<TeachingSessionDetail> {
  return request<TeachingSessionDetail>(token, "/sessions", {
    method: "POST",
    body: JSON.stringify({ source_id: sourceId }),
  });
}

export function getSession(token: string, sessionId: string): Promise<TeachingSessionDetail> {
  return request<TeachingSessionDetail>(token, `/sessions/${sessionId}`);
}

export function listSessions(token: string, offset = 0, limit = 20): Promise<SessionList> {
  const query = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  return request<SessionList>(token, `/sessions?${query.toString()}`);
}

export function submitTurn(
  token: string,
  sessionId: string,
  content: string,
): Promise<TurnExchange> {
  return request<TurnExchange>(token, `/sessions/${sessionId}/turns`, {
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

  return request<TurnExchange>(token, `/sessions/${sessionId}/voice-turns`, {
    method: "POST",
    body: formData,
  });
}
