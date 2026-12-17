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
      status: "synthesized",
      summary: "Decomposes distributed consensus into leader election and log replication.",
      verified_pillar_indices: [0, 1, 2, 3],
      total_pillars: 4,
      edge_count: 1,
      created_at: "2026-11-13T10:00:00Z",
      updated_at: "2026-11-13T10:00:00Z",
    },
    {
      id: "node-2",
      source_id: "src-2",
      last_session_id: "sess-2",
      concept_name: "Write-Ahead Logging",
      domain: "tech",
      status: "forming",
      summary: "Flushes sequential logs before mutating pages.",
      verified_pillar_indices: [0, 1],
      total_pillars: 3,
      edge_count: 1,
      created_at: "2026-11-13T10:05:00Z",
      updated_at: "2026-11-13T10:05:00Z",
    },
  ],
  edges: [
    {
      id: "edge-1",
      source_node_id: "node-2",
      target_node_id: "node-1",
      source_concept_name: "Write-Ahead Logging",
      target_concept_name: "Raft Consensus Protocol",
      relation_type: "extends",
      explanation:
        "Raft replicates state-machine logs using sequential durability guarantees analogous to WAL.",
      weight: 0.9,
      created_at: "2026-11-13T10:06:00Z",
    },
  ],
  stats: {
    total_nodes: 2,
    synthesized_count: 1,
    grounded_count: 0,
    forming_count: 1,
    misaligned_count: 0,
    total_edges: 1,
  },
  vault_telemetry: {
    owner_subject: "user-123",
    grounded_count: 0,
    synthesized_count: 1,
    forming_count: 1,
    misaligned_count: 0,
    total_synapses: 1,
    sessions_completed: 2,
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

  it("renders honest HUD telemetry, segmented SVG rings, and X/N ratios without percentages or XP", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    await waitFor(() => {
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
      expect(screen.getByText(/Synapses/i)).toBeInTheDocument();
      expect(screen.getAllByText(/Grounded/i).length).toBeGreaterThanOrEqual(2);
    });

    // Zero LVL / XP / % badges
    expect(screen.queryByText(/LVL/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/XP/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();

    // Check Nodes & segmented SVG rings (without X/N text inside SVG circles)
    expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    expect(screen.getByText("Write-Ahead Logging")).toBeInTheDocument();
    expect(screen.getByTestId("segmented-ring-node-1")).toBeInTheDocument();
    expect(screen.getByTestId("segmented-ring-node-2")).toBeInTheDocument();
    expect(screen.queryByText("2/3")).not.toBeInTheDocument();
  });

  it("opens Node Inspector with Mechanisms Verified and adaptive CTAs and keeps it open after click", async () => {
    const user = userEvent.setup();
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);
    const onStartTeaching = vi.fn();

    renderWithClient(<KnowledgeGraphCanvas onStartTeachingSource={onStartTeaching} />);

    await waitFor(() => {
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    });

    await user.click(screen.getByText("Raft Consensus Protocol"));

    const inspector = await screen.findByRole("complementary", { name: /node inspector/i });
    expect(inspector).toBeInTheDocument();
    expect(within(inspector).getByText("Synthesized")).toBeInTheDocument();
    expect(within(inspector).getByText("4 / 4")).toBeInTheDocument();
    expect(within(inspector).getByText(/Mechanisms Verified/i)).toBeInTheDocument();
    expect(
      within(inspector).getByRole("button", { name: /reinforce concept/i }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /reinforce concept/i }));
    expect(onStartTeaching).toHaveBeenCalledWith("src-1");

    // Inspect forming node -> inspector stays open with 2 / 3 Mechanisms Verified and Continue & Ground CTA
    await user.click(screen.getAllByText("Write-Ahead Logging")[0]);
    const formingInspector = await screen.findByRole("complementary", { name: /node inspector/i });
    expect(within(formingInspector).getByText("2 / 3")).toBeInTheDocument();
    expect(within(formingInspector).getByText(/Mechanisms Verified/i)).toBeInTheDocument();
    const continueBtn = within(formingInspector).getByRole("button", {
      name: /continue & ground/i,
    });
    expect(continueBtn).toBeInTheDocument();

    await user.click(continueBtn);
    expect(onStartTeaching).toHaveBeenCalledWith("src-2");
  });

  it("opens Relationship Inspector Card when clicking an edge", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    await waitFor(() => {
      expect(screen.getByTestId("edge-hit-edge-1")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByTestId("edge-hit-edge-1"));

    await waitFor(() => {
      const inspector = screen.getByRole("complementary", { name: /relationship inspector/i });
      expect(inspector).toBeInTheDocument();
      expect(within(inspector).getByText("extends")).toBeInTheDocument();
      expect(within(inspector).getByText("Weight: 0.90")).toBeInTheDocument();
    });
  });

  it("filters graph by epistemic status (Synthesized, Grounded, Forming, Misaligned) and domain", async () => {
    const getGraphSpy = vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    await waitFor(() => {
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    });

    const groundedBtn = screen.getByRole("button", { name: /^Grounded$/i });
    await userEvent.click(groundedBtn);
    expect(getGraphSpy).toHaveBeenCalledWith("mock-test-jwt-token", {
      status: "grounded",
      domain: undefined,
    });

    const domainSelect = screen.getByRole("combobox", { name: /filter by domain/i });
    await userEvent.selectOptions(domainSelect, "tech");
    expect(getGraphSpy).toHaveBeenCalledWith("mock-test-jwt-token", {
      status: "grounded",
      domain: "tech",
    });
  });

  it("renders empty state when graph contains no nodes", async () => {
    const emptyData: KnowledgeGraphResponse = {
      nodes: [],
      edges: [],
      stats: {
        total_nodes: 0,
        synthesized_count: 0,
        grounded_count: 0,
        forming_count: 0,
        misaligned_count: 0,
        total_edges: 0,
      },
      vault_telemetry: {
        owner_subject: "user-123",
        grounded_count: 0,
        synthesized_count: 0,
        forming_count: 0,
        misaligned_count: 0,
        total_synapses: 0,
        sessions_completed: 0,
      },
    };
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(emptyData);
    const onNavCurated = vi.fn();

    renderWithClient(<KnowledgeGraphCanvas onNavigateCurated={onNavCurated} />);

    await waitFor(() => {
      expect(screen.getByText("Personal Knowledge Graph Empty")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /explore curated feed/i })).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: /explore curated feed/i }));
    expect(onNavCurated).toHaveBeenCalledTimes(1);
  });

  it("renders explicit error panel with retry button when graph query fails", async () => {
    const user = userEvent.setup();
    const getGraphSpy = vi
      .spyOn(graphApi, "getKnowledgeGraph")
      .mockRejectedValueOnce(new Error("Network error loading graph"))
      .mockResolvedValueOnce(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    const alert = await screen.findByRole("alert");
    expect(alert).toBeInTheDocument();
    expect(within(alert).getByText("Failed to Load Knowledge Graph")).toBeInTheDocument();
    expect(within(alert).getByText("Network error loading graph")).toBeInTheDocument();
    expect(screen.queryByText("Personal Knowledge Graph Empty")).not.toBeInTheDocument();

    await user.click(within(alert).getByRole("button", { name: /retry/i }));

    await waitFor(() => {
      expect(getGraphSpy).toHaveBeenCalledTimes(2);
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    });
  });

  it("distinguishes filtered 0-match empty state from truly empty graph and resets filters", async () => {
    const user = userEvent.setup();
    const filteredEmptyData: KnowledgeGraphResponse = {
      nodes: [],
      edges: [],
      stats: {
        total_nodes: 2,
        synthesized_count: 0,
        grounded_count: 1,
        forming_count: 1,
        misaligned_count: 0,
        total_edges: 0,
      },
      vault_telemetry: {
        owner_subject: "user-123",
        grounded_count: 1,
        synthesized_count: 0,
        forming_count: 1,
        misaligned_count: 0,
        total_synapses: 0,
        sessions_completed: 2,
      },
    };
    const getGraphSpy = vi
      .spyOn(graphApi, "getKnowledgeGraph")
      .mockResolvedValueOnce(filteredEmptyData)
      .mockResolvedValueOnce(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas initialStatusFilter="synthesized" />);

    await waitFor(() => {
      expect(screen.getByText("No Concepts Match Active Filters")).toBeInTheDocument();
    });
    expect(screen.queryByText("Personal Knowledge Graph Empty")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Reset Filters/i }));

    await waitFor(() => {
      expect(getGraphSpy).toHaveBeenLastCalledWith("mock-test-jwt-token", {
        status: undefined,
        domain: undefined,
      });
      expect(screen.getByText("Raft Consensus Protocol")).toBeInTheDocument();
    });
  });

  it("does not open Node Inspector when dragging a node, but opens on click", async () => {
    vi.spyOn(graphApi, "getKnowledgeGraph").mockResolvedValue(MOCK_GRAPH_DATA);

    renderWithClient(<KnowledgeGraphCanvas />);

    const nodeLabel = await screen.findByText("Raft Consensus Protocol");
    const nodeGroup = nodeLabel.closest("g");
    expect(nodeGroup).not.toBeNull();
    const initialTransform = nodeGroup!.getAttribute("transform");

    // Drag (> 4px move) followed by trailing click must move the node without opening Node Inspector
    fireEvent(
      nodeGroup!,
      new MouseEvent("pointerdown", { bubbles: true, clientX: 100, clientY: 100 }),
    );
    fireEvent(
      nodeGroup!,
      new MouseEvent("pointermove", { bubbles: true, clientX: 180, clientY: 140 }),
    );
    fireEvent(
      nodeGroup!,
      new MouseEvent("pointerup", { bubbles: true, clientX: 180, clientY: 140 }),
    );
    fireEvent.click(nodeGroup!);

    expect(nodeGroup!.getAttribute("transform")).not.toBe(initialTransform);
    expect(
      screen.queryByRole("complementary", { name: /node inspector/i }),
    ).not.toBeInTheDocument();

    // Clean click without drag opens Node Inspector
    fireEvent(
      nodeGroup!,
      new MouseEvent("pointerdown", { bubbles: true, clientX: 180, clientY: 140 }),
    );
    fireEvent(
      nodeGroup!,
      new MouseEvent("pointerup", { bubbles: true, clientX: 180, clientY: 140 }),
    );
    fireEvent.click(nodeGroup!);

    expect(
      await screen.findByRole("complementary", { name: /node inspector/i }),
    ).toBeInTheDocument();
  });
});
