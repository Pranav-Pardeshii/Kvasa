import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as graphApi from "../api/graph-api";
import type { KnowledgeGraphResponse } from "../types/graph-types";
import { KnowledgeGraphCanvas } from "./knowledge-graph-canvas";

vi.mock("../../auth/auth-provider", () => ({
  useAuth: () => ({
    configured: true,
    loading: false,
    session: {
      access_token: "mock-test-jwt-token",
      user: { id: "user-123" },
    },
    signOut: vi.fn(),
  }),
}));

const MOCK_GRAPH_DATA: KnowledgeGraphResponse = {
  nodes: [
    {
      id: "node-1",
      source_id: "src-1",
      last_session_id: "sess-1",
      concept_name: "Raft Consensus Protocol",
      domain: "tech",
      status: "mastered",
      summary: "Decomposes distributed consensus into leader election and log replication.",
      mastery_score: 85,
      mastered_pillar_indices: [0, 1, 2, 3],
      total_pillars: 4,
      created_at: "2026-11-13T10:00:00Z",
      updated_at: "2026-11-13T10:00:00Z",
    },
    {
      id: "node-2",
      source_id: "src-2",
      last_session_id: "sess-2",
      concept_name: "Paxos Consensus Protocol",
      domain: "tech",
      status: "partial",
      summary: "Achieves distributed agreement across network partitions via dual rounds.",
      mastery_score: 60,
      mastered_pillar_indices: [0, 1],
      total_pillars: 3,
      created_at: "2026-11-13T10:05:00Z",
      updated_at: "2026-11-13T10:05:00Z",
    },
  ],
  edges: [
    {
      id: "edge-1",
      source_node_id: "node-2",
      target_node_id: "node-1",
      source_concept_name: "Paxos Consensus Protocol",
      target_concept_name: "Raft Consensus Protocol",
      relation_type: "extends",
      explanation:
        "Raft was formally designed to offer equivalent safety guarantees to Paxos with higher pedagogical understandability.",
      weight: 0.9,
      created_at: "2026-11-13T10:06:00Z",
    },
  ],
  stats: {
    total_nodes: 2,
    mastered_count: 1,
    partial_count: 1,
    misconception_count: 0,
    total_edges: 1,
  },
  user_profile: {
    owner_subject: "user-123",
    xp: 350,
    student_level: 2,
    streak_days: 3,
    sessions_completed: 4,
    concepts_mastered: 1,
    xp_to_next_level: 150,
  },
};

function renderWithClient(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe("KnowledgeGraphCanvas Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders HUD telemetry and nodes on the canvas", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    // Check Telemetry Pill
    await waitFor(() => {
      expect(screen.getByText(/1 Mastered/i)).toBeInTheDocument();
      expect(screen.getByText(/1 Synapses/i)).toBeInTheDocument();
      expect(screen.getByText(/LVL 2/i)).toBeInTheDocument();
      expect(screen.getByText(/350 XP/i)).toBeInTheDocument();
    });

    // Check Node labels
    expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    expect(screen.getByText("Paxos Consensus Protocol")).toBeInTheDocument();
    expect(screen.getByText("85%")).toBeInTheDocument();
    expect(screen.getByText("60%")).toBeInTheDocument();
  });

  it("opens Node Inspector Panel when clicking a node", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);
    const onStartTeaching = vi.fn();

    renderWithClient(<KnowledgeGraphCanvas onStartTeachingSource={onStartTeaching} />);

    await waitFor(() => {
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    });

    // Click the node text / circle
    fireEvent.pointerDown(screen.getByText("Raft Consensus Protocol"));

    // Verify Inspector opens
    await waitFor(() => {
      expect(screen.getByRole("complementary", { name: /node inspector/i })).toBeInTheDocument();
      expect(
        screen.getByText(
          "Decomposes distributed consensus into leader election and log replication.",
        ),
      ).toBeInTheDocument();
      expect(screen.getByText("85% Mastery")).toBeInTheDocument();
      expect(screen.getByText("4 / 4 Pillars")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /reinforce concept/i })).toBeInTheDocument();
    });

    // Click Reinforce Concept CTA
    await userEvent.click(screen.getByRole("button", { name: /reinforce concept/i }));
    expect(onStartTeaching).toHaveBeenCalledWith("src-1");
  });

  it("renders X / N Pillars badge and Continue & Reinforce CTA for partial node", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);
    const onStartTeaching = vi.fn();

    renderWithClient(<KnowledgeGraphCanvas onStartTeachingSource={onStartTeaching} />);

    await waitFor(() => {
      expect(screen.getByText("Paxos Consensus Protocol")).toBeInTheDocument();
    });

    fireEvent.pointerDown(screen.getByText("Paxos Consensus Protocol"));

    await waitFor(() => {
      expect(screen.getByRole("complementary", { name: /node inspector/i })).toBeInTheDocument();
      expect(screen.getByText("2 / 3 Pillars")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /continue & reinforce/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /continue & reinforce/i }));
    expect(onStartTeaching).toHaveBeenCalledWith("src-2");
  });

  it("opens Relationship Inspector Card when clicking an edge (AC-009)", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    await waitFor(() => {
      expect(screen.getByTestId("edge-hit-edge-1")).toBeInTheDocument();
    });

    // Click the edge hit target
    fireEvent.click(screen.getByTestId("edge-hit-edge-1"));

    // Verify Relationship Inspector opens with explanation and relation type
    await waitFor(() => {
      const inspector = screen.getByRole("complementary", { name: /relationship inspector/i });
      expect(inspector).toBeInTheDocument();
      expect(within(inspector).getByText("extends")).toBeInTheDocument();
      expect(
        within(inspector).getByText(
          /Raft was formally designed to offer equivalent safety guarantees to Paxos with higher pedagogical understandability./i,
        ),
      ).toBeInTheDocument();
      expect(within(inspector).getByText("Weight: 0.90")).toBeInTheDocument();
    });
  });

  it("filters graph by status and domain via HUD controls", async () => {
    const getGraphSpy = vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    await waitFor(() => {
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    });

    // Click Mastered filter pill
    const masteredBtn = screen.getByRole("button", { name: /mastered/i });
    await userEvent.click(masteredBtn);

    expect(getGraphSpy).toHaveBeenCalledWith("mock-test-jwt-token", {
      status: "mastered",
      domain: undefined,
    });

    // Change Domain Selector
    const domainSelect = screen.getByRole("combobox", { name: /filter by domain/i });
    await userEvent.selectOptions(domainSelect, "tech");

    expect(getGraphSpy).toHaveBeenCalledWith("mock-test-jwt-token", {
      status: "mastered",
      domain: "tech",
    });
  });

  it("renders purposeful empty state when graph contains no nodes", async () => {
    const emptyData: KnowledgeGraphResponse = {
      nodes: [],
      edges: [],
      stats: {
        total_nodes: 0,
        mastered_count: 0,
        partial_count: 0,
        misconception_count: 0,
        total_edges: 0,
      },
      user_profile: {
        owner_subject: "user-123",
        xp: 0,
        student_level: 1,
        streak_days: 1,
        sessions_completed: 0,
        concepts_mastered: 0,
        xp_to_next_level: 250,
      },
    };
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(emptyData);
    const onNavCurated = vi.fn();

    renderWithClient(<KnowledgeGraphCanvas onNavigateCurated={onNavCurated} />);

    await waitFor(() => {
      expect(screen.getByText("Personal Knowledge Graph Empty")).toBeInTheDocument();
      expect(
        screen.getByText(/Mint your first conceptual nodes into this obsidian canvas/i),
      ).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /explore curated feed/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /explore curated feed/i }));
    expect(onNavCurated).toHaveBeenCalledTimes(1);
  });
});
