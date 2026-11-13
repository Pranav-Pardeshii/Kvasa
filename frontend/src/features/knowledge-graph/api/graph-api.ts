import type {
  ConceptNodeDetailResponse,
  GraphFilterOptions,
  KnowledgeGraphResponse,
} from "../types/graph-types";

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

export function getKnowledgeGraph(
  token: string,
  filters?: GraphFilterOptions,
): Promise<KnowledgeGraphResponse> {
  const params = new URLSearchParams();
  if (filters?.status) {
    params.set("status", filters.status);
  }
  if (filters?.domain) {
    params.set("domain", filters.domain);
  }
  const queryStr = params.toString() ? `?${params.toString()}` : "";
  return request<KnowledgeGraphResponse>(token, `/graph${queryStr}`);
}

export function getConceptNodeDetail(
  token: string,
  nodeId: string,
): Promise<ConceptNodeDetailResponse> {
  return request<ConceptNodeDetailResponse>(token, `/graph/nodes/${nodeId}`);
}
