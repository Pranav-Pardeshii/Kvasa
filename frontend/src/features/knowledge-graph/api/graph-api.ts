import { apiRequest } from "../../../lib/api/client";
import type {
  ConceptNodeDetailResponse,
  GraphFilterOptions,
  KnowledgeGraphResponse,
} from "../types/graph-types";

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
  return apiRequest<KnowledgeGraphResponse>(token, `/graph${queryStr}`);
}

export function getConceptNodeDetail(
  token: string,
  nodeId: string,
): Promise<ConceptNodeDetailResponse> {
  return apiRequest<ConceptNodeDetailResponse>(token, `/graph/nodes/${nodeId}`);
}
