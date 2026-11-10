export type DomainType = "tech" | "science" | "psychology" | "economics" | "philosophy";

export interface Source {
  id: string;
  title: string;
  url: string | null;
  domain: DomainType;
  is_curated: boolean;
  created_at: string;
  updated_at: string;
}

export interface SourceDetail extends Source {
  content_markdown: string;
}

export interface OffsetPagination {
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface SourceList {
  items: Source[];
  pagination: OffsetPagination;
}

export interface CuratedSource {
  id: string;
  title: string;
  domain: DomainType;
  content_markdown: string;
  url: string | null;
  is_curated: boolean;
  created_at: string;
}

export interface SourceIngestInput {
  url?: string;
  title?: string;
  domain: DomainType;
  content_markdown?: string;
}

interface ApiProblemDetails {
  title?: string;
  detail?: string;
  code?: string;
}

async function request<T>(token: string, path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init?.body && !headers.has("Content-Type")) {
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

export function listCuratedSources(token: string, domain?: string): Promise<CuratedSource[]> {
  const query = domain ? `?domain=${encodeURIComponent(domain)}` : "";
  return request<CuratedSource[]>(token, `/sources/curated${query}`);
}

export function listUserSources(token: string, offset = 0, limit = 20): Promise<SourceList> {
  const query = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  return request<SourceList>(token, `/sources?${query.toString()}`);
}

export function getSourceDetail(token: string, sourceId: string): Promise<SourceDetail> {
  return request<SourceDetail>(token, `/sources/${sourceId}`);
}

export function ingestSource(token: string, input: SourceIngestInput): Promise<Source> {
  return request<Source>(token, "/sources", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function deleteSource(token: string, sourceId: string): Promise<void> {
  return request<void>(token, `/sources/${sourceId}`, {
    method: "DELETE",
  });
}
