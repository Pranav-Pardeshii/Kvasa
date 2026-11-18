import type { UserProfileResponse } from "../../sessions/api/sessions-api";
import type { DomainType } from "../../sources/api/sources-api";

export type ConceptNodeStatus = "mastered" | "partial" | "misconception";

export interface ConceptNodeResponse {
  id: string;
  source_id: string | null;
  last_session_id: string | null;
  concept_name: string;
  domain: string;
  status: ConceptNodeStatus;
  summary: string;
  mastery_score: number;
  mastered_pillar_indices?: number[];
  total_pillars?: number;
  created_at: string;
  updated_at: string;
}

export interface ConceptEdgeResponse {
  id: string;
  source_node_id: string;
  target_node_id: string;
  source_concept_name: string;
  target_concept_name: string;
  relation_type: string;
  explanation: string;
  weight: number;
  created_at: string;
}

export interface GraphStatsResponse {
  total_nodes: number;
  mastered_count: number;
  partial_count: number;
  misconception_count: number;
  total_edges: number;
}

export interface KnowledgeGraphResponse {
  nodes: ConceptNodeResponse[];
  edges: ConceptEdgeResponse[];
  stats: GraphStatsResponse;
  user_profile: UserProfileResponse;
}

export interface ConceptNodeDetailResponse extends ConceptNodeResponse {
  edges: ConceptEdgeResponse[];
}

export interface GraphFilterOptions {
  status?: ConceptNodeStatus;
  domain?: DomainType;
}
