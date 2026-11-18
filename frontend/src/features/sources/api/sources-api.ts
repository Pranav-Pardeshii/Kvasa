import { apiRequest } from "../../../lib/api/client";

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

export function listCuratedSources(token: string, domain?: string): Promise<CuratedSource[]> {
  const query = domain ? `?domain=${encodeURIComponent(domain)}` : "";
  return apiRequest<CuratedSource[]>(token, `/sources/curated${query}`);
}

export function listUserSources(token: string, offset = 0, limit = 20): Promise<SourceList> {
  const query = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  return apiRequest<SourceList>(token, `/sources?${query.toString()}`);
}

export function getSourceDetail(token: string, sourceId: string): Promise<SourceDetail> {
  return apiRequest<SourceDetail>(token, `/sources/${sourceId}`);
}

export function ingestSource(token: string, input: SourceIngestInput): Promise<Source> {
  return apiRequest<Source>(token, "/sources", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function deleteSource(token: string, sourceId: string): Promise<void> {
  return apiRequest<void>(token, `/sources/${sourceId}`, {
    method: "DELETE",
  });
}
