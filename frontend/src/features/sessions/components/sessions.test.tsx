import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";

import type {
  SessionEvaluationResponse,
  SessionTurn,
  TeachingSession,
  TeachingSessionDetail,
  UserProfileResponse,
} from "../api/sessions-api";
import * as sessionsApi from "../api/sessions-api";
import { ChatDialogue } from "./chat-dialogue";
import { EvaluationScorecard } from "./evaluation-scorecard";
import { SessionHistory } from "./session-history";
import { StudentBrainMeter } from "./student-brain-meter";
import { StudioInput } from "./studio-input";
import { TeachingStudio } from "../pages/teaching-studio";

const MOCK_SESSION: TeachingSessionDetail = {
  id: "22222222-2222-2222-2222-222222222222",
  source_id: "11111111-1111-1111-1111-111111111111",
  source_title: "How Distributed Consensus Works: The Core of Raft",
  domain: "tech",
  status: "active",
  comprehension_stage: "confused",
  overall_score: null,
  accuracy_score: null,
  clarity_score: null,
  jargon_simplicity_score: null,
  completeness_score: null,
  covered_points: [],
  missed_points: [],
  feedback_summary: null,
  xp_awarded: 0,
  evaluated_at: null,
  created_at: "2026-11-10T00:00:00Z",
  updated_at: "2026-11-10T00:00:00Z",
  turns: [
    {
      id: "turn-1",
      role: "student",
      content:
        "Hi! I'm your student for today. I haven't read anything about this topic, but I'm eager to learn. What is this concept about?",
      flagged_jargon: [],
      input_mode: "text",
      turn_order: 1,
      created_at: "2026-11-10T00:00:01Z",
    },
  ],
};

// Mock the Auth provider hook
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

describe("StudentBrainMeter", () => {
  it("renders stage 1 confused novice state correctly", () => {
    render(<StudentBrainMeter stage="confused" />);

    expect(screen.getByText("Confused Novice")).toBeInTheDocument();
    expect(screen.getByText("Stage 1")).toBeInTheDocument();
    expect(screen.getByText(/Unfamiliar with the core concepts/i)).toBeInTheDocument();
  });

  it("renders stage 2 grasping basics state", () => {
    render(<StudentBrainMeter stage="grasping_basics" />);

    expect(screen.getByText("Grasping Basics")).toBeInTheDocument();
    expect(screen.getByText("Stage 2")).toBeInTheDocument();
  });

  it("renders stage 3 probing mechanisms state", () => {
    render(<StudentBrainMeter stage="probing_mechanisms" />);

    expect(screen.getByText("Probing Mechanisms")).toBeInTheDocument();
    expect(screen.getByText("Stage 3")).toBeInTheDocument();
  });

  it("renders stage 4 ready for evaluation and fires evaluate button", async () => {
    const user = userEvent.setup();
    const onEvaluate = vi.fn();

    render(<StudentBrainMeter stage="ready_for_evaluation" onEvaluateClick={onEvaluate} />);

    expect(screen.getByText("Ready for Evaluation")).toBeInTheDocument();
    const evalButton = screen.getByRole("button", { name: /Evaluate Session/i });
    expect(evalButton).toBeInTheDocument();

    await user.click(evalButton);
    expect(onEvaluate).toHaveBeenCalledTimes(1);
  });

  it("renders blind segmented progress bar when totalPillars > 0 without leaking rubric labels", () => {
    render(<StudentBrainMeter stage="grasping_basics" coveredPillarsCount={2} totalPillars={4} />);

    expect(screen.getByText("2 / 4")).toBeInTheDocument();
    expect(screen.getByText(/Core Mechanisms Covered/i)).toBeInTheDocument();
    expect(screen.getByText("Grasping Basics")).toBeInTheDocument();
    expect(screen.getByText("1")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText("4")).toBeInTheDocument();
    // Invariant: no rubric concept names leaked
    expect(screen.queryByText(/Raft Consensus/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Leader Election/i)).not.toBeInTheDocument();
  });
});

describe("ChatDialogue", () => {
  const turns: SessionTurn[] = [
    {
      id: "t-1",
      role: "student",
      content: "What is Raft?",
      flagged_jargon: [],
      input_mode: "text",
      turn_order: 1,
      created_at: "2026-11-10T00:00:00Z",
    },
    {
      id: "t-2",
      role: "user",
      content: "Raft maintains consensus across distributed nodes.",
      flagged_jargon: [],
      input_mode: "voice",
      turn_order: 2,
      created_at: "2026-11-10T00:00:05Z",
    },
    {
      id: "t-3",
      role: "student",
      content: "Wait, what does consensus mean?",
      flagged_jargon: ["consensus"],
      input_mode: "text",
      turn_order: 3,
      created_at: "2026-11-10T00:00:10Z",
    },
  ];

  it("renders turns, voice indicator, and flagged jargon banner", () => {
    render(<ChatDialogue turns={turns} />);

    expect(screen.getByText("What is Raft?")).toBeInTheDocument();
    expect(
      screen.getByText("Raft maintains consensus across distributed nodes."),
    ).toBeInTheDocument();
    expect(screen.getByText("Voice")).toBeInTheDocument();
    expect(screen.getByText(/Flagged Jargon/i)).toBeInTheDocument();
    expect(screen.getAllByText(/consensus/i).length).toBeGreaterThanOrEqual(1);
  });
});

describe("StudioInput", () => {
  it("allows typing and submitting an explanation", async () => {
    const user = userEvent.setup();
    const onSendText = vi.fn().mockResolvedValue(undefined);
    const onSendVoice = vi.fn().mockResolvedValue(undefined);

    render(<StudioInput onSendText={onSendText} onSendVoice={onSendVoice} />);

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    const sendButton = screen.getByRole("button", { name: /Submit teaching explanation/i });

    expect(sendButton).toBeDisabled();

    await user.type(textarea, "Think of consensus like friends voting on a movie to watch.");
    expect(sendButton).toBeEnabled();

    await user.click(sendButton);
    expect(onSendText).toHaveBeenCalledWith(
      "Think of consensus like friends voting on a movie to watch.",
    );
  });

  it("displays voice recording button and controls", async () => {
    const onSendText = vi.fn().mockResolvedValue(undefined);
    const onSendVoice = vi.fn().mockResolvedValue(undefined);

    render(<StudioInput onSendText={onSendText} onSendVoice={onSendVoice} />);

    const voiceButton = screen.getByRole("button", { name: /Record voice explanation/i });
    expect(voiceButton).toBeInTheDocument();
  });

  it("preserves the user's text when onSendText rejects", async () => {
    const user = userEvent.setup();
    const onSendText = vi.fn().mockRejectedValue(new Error("503 Service Unavailable"));
    const onSendVoice = vi.fn().mockResolvedValue(undefined);

    render(<StudioInput onSendText={onSendText} onSendVoice={onSendVoice} />);

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    await user.type(textarea, "Critical explanation that must not be lost on failure.");

    const sendButton = screen.getByRole("button", { name: /Submit teaching explanation/i });
    await user.click(sendButton);

    expect(onSendText).toHaveBeenCalledWith(
      "Critical explanation that must not be lost on failure.",
    );
    expect(textarea).toHaveValue("Critical explanation that must not be lost on failure.");
  });
});

describe("TeachingStudio", () => {
  it("renders studio header, brain meter, and initial student turn", () => {
    const onBack = vi.fn();

    render(<TeachingStudio initialSession={MOCK_SESSION} onBack={onBack} />);

    expect(
      screen.getByText("How Distributed Consensus Works: The Core of Raft"),
    ).toBeInTheDocument();
    expect(screen.getByText("Confused Novice")).toBeInTheDocument();
    expect(screen.getByText(/I'm your student for today/i)).toBeInTheDocument();
  });

  it("submits explanation and updates dialogue with student reply", async () => {
    const user = userEvent.setup();
    const onBack = vi.fn();

    // Mock global fetch for turn submission
    const mockExchange = {
      user_turn: {
        id: "turn-user-2",
        role: "user",
        content: "Imagine a group of servers choosing a leader to make decisions.",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 2,
        created_at: "2026-11-10T00:00:15Z",
      },
      student_turn: {
        id: "turn-student-3",
        role: "student",
        content: "Oh, so it works like an election! What happens if the leader crashes?",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 3,
        created_at: "2026-11-10T00:00:20Z",
      },
      comprehension_stage: "grasping_basics",
      covered_pillars_count: 0,
      total_pillars: 0,
    };

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify(mockExchange), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(<TeachingStudio initialSession={MOCK_SESSION} onBack={onBack} />);

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    await user.type(textarea, "Imagine a group of servers choosing a leader to make decisions.");

    const explainButton = screen.getByRole("button", { name: /Submit teaching explanation/i });
    await user.click(explainButton);

    await waitFor(() => {
      expect(
        screen.getByText("Oh, so it works like an election! What happens if the leader crashes?"),
      ).toBeInTheDocument();
    });

    expect(screen.getByText("Grasping Basics")).toBeInTheDocument();
    fetchSpy.mockRestore();
  });

  it("updates coveredPillarsCount and segmented meter after turn submission", async () => {
    const user = userEvent.setup();
    const onBack = vi.fn();
    const sessionWithPillars: TeachingSessionDetail = {
      ...MOCK_SESSION,
      covered_pillars_count: 1,
      total_pillars: 4,
    };

    const mockExchange = {
      user_turn: {
        id: "turn-user-2",
        role: "user" as const,
        content: "Explaining the second mechanism.",
        flagged_jargon: [],
        input_mode: "text" as const,
        turn_order: 2,
        created_at: "2026-11-10T00:00:15Z",
      },
      student_turn: {
        id: "turn-student-3",
        role: "student" as const,
        content: "Got it! That makes sense.",
        flagged_jargon: [],
        input_mode: "text" as const,
        turn_order: 3,
        created_at: "2026-11-10T00:00:20Z",
      },
      comprehension_stage: "probing_mechanisms" as const,
      covered_pillars_count: 2,
      total_pillars: 4,
    };

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify(mockExchange), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    render(<TeachingStudio initialSession={sessionWithPillars} onBack={onBack} />);

    expect(screen.getByText("1 / 4")).toBeInTheDocument();

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    await user.type(textarea, "Explaining the second mechanism.");

    const explainButton = screen.getByRole("button", { name: /Submit teaching explanation/i });
    await user.click(explainButton);

    await waitFor(() => {
      expect(screen.getByText("2 / 4")).toBeInTheDocument();
    });

    fetchSpy.mockRestore();
  });
});

describe("EvaluationScorecard", () => {
  const mockMasteredEvaluation: SessionEvaluationResponse = {
    session_id: "22222222-2222-2222-2222-222222222222",
    source_id: "11111111-1111-1111-1111-111111111111",
    status: "completed",
    mastered: true,
    overall_score: 82,
    accuracy_score: 85,
    clarity_score: 80,
    jargon_simplicity_score: 78,
    completeness_score: 83,
    covered_points: [
      "Leader election ensures a single coordinator at any term",
      "Heartbeats maintain leadership authority without log inconsistencies",
    ],
    missed_points: ["Log compaction through snapshots was omitted"],
    feedback_summary:
      "Your explanation demonstrated clear causal reasoning in plain language. The core leader election mechanism was well articulated.",
    xp_awarded: 132,
    evaluated_at: "2026-11-10T00:05:00Z",
    covered_pillars_count: 3,
    total_pillars: 3,
    newly_mastered_pillars_count: 3,
    pillar_verdicts: [
      {
        pillar_index: 0,
        pillar_name: "Leader Election",
        status: "mastered",
        reason: "Clearly articulated majority voting.",
      },
      {
        pillar_index: 1,
        pillar_name: "Log Replication",
        status: "mastered",
        reason: "Explained entry matching invariant.",
      },
      {
        pillar_index: 2,
        pillar_name: "Safety Invariants",
        status: "mastered",
        reason: "Addressed leader completeness.",
      },
    ],
    user_profile: {
      owner_subject: "user-123",
      xp: 132,
      student_level: 1,
      streak_days: 1,
      sessions_completed: 1,
      concepts_mastered: 1,
      xp_to_next_level: 118,
    },
  };

  const mockRefinementEvaluation: SessionEvaluationResponse = {
    ...mockMasteredEvaluation,
    mastered: false,
    overall_score: 55,
    xp_awarded: 55,
    covered_pillars_count: 1,
    total_pillars: 3,
    newly_mastered_pillars_count: 1,
    pillar_verdicts: [
      {
        pillar_index: 0,
        pillar_name: "Leader Election",
        status: "mastered",
        reason: "Clearly articulated majority voting.",
      },
      {
        pillar_index: 1,
        pillar_name: "Log Replication",
        status: "partial",
        reason: "Omitted follower rejection on term mismatch.",
      },
      {
        pillar_index: 2,
        pillar_name: "Safety Invariants",
        status: "missed",
        reason: "Did not explain commit rules.",
      },
    ],
    feedback_summary:
      "The explanation was too brief or relied on unexplained technical terminology.",
  };

  it("renders mastery achieved banner when overall_score >= 70", () => {
    render(
      <EvaluationScorecard
        evaluation={mockMasteredEvaluation}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(screen.getByText(/Mastery Achieved! Added to Knowledge Graph/i)).toBeInTheDocument();
    expect(screen.getByText("82")).toBeInTheDocument();
    expect(screen.getByText("+132 XP")).toBeInTheDocument();
    expect(screen.getByText("Level 1")).toBeInTheDocument();
  });

  it("renders needs refinement banner when overall_score < 70", () => {
    render(
      <EvaluationScorecard
        evaluation={mockRefinementEvaluation}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(screen.getByText(/Needs Refinement/i)).toBeInTheDocument();
    expect(screen.getByText("55")).toBeInTheDocument();
  });

  it("renders all 4 sub-score labels and gauges", () => {
    render(
      <EvaluationScorecard
        evaluation={mockMasteredEvaluation}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(screen.getByText("Accuracy")).toBeInTheDocument();
    expect(screen.getByText("Clarity")).toBeInTheDocument();
    expect(screen.getByText("Simplicity")).toBeInTheDocument();
    expect(screen.getByText("Completeness")).toBeInTheDocument();
    expect(screen.getByText("85%")).toBeInTheDocument();
    expect(screen.getByText("80%")).toBeInTheDocument();
    expect(screen.getByText("78%")).toBeInTheDocument();
    expect(screen.getByText("83%")).toBeInTheDocument();
  });

  it("renders covered points and missed opportunities", () => {
    render(
      <EvaluationScorecard
        evaluation={mockMasteredEvaluation}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(
      screen.getByText("Leader election ensures a single coordinator at any term"),
    ).toBeInTheDocument();
    expect(screen.getByText("Log compaction through snapshots was omitted")).toBeInTheDocument();
    expect(
      screen.getByText(/Your explanation demonstrated clear causal reasoning/i),
    ).toBeInTheDocument();
  });

  it("fires retry and back to feed actions", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    const onBackToFeed = vi.fn();

    render(
      <EvaluationScorecard
        evaluation={mockMasteredEvaluation}
        onRetry={onRetry}
        onBackToFeed={onBackToFeed}
      />,
    );

    const retryBtn = screen.getByRole("button", { name: /Retry Teaching/i });
    const backBtn = screen.getByRole("button", { name: /Back to Feed/i });

    await user.click(retryBtn);
    expect(onRetry).toHaveBeenCalledTimes(1);

    await user.click(backBtn);
    expect(onBackToFeed).toHaveBeenCalledTimes(1);
  });

  it("renders per-pillar verdicts with status badges and Judge reasons", () => {
    render(
      <EvaluationScorecard
        evaluation={mockRefinementEvaluation}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(screen.getByText("Concept Pillar Breakdown")).toBeInTheDocument();
    expect(screen.getByText("Leader Election")).toBeInTheDocument();
    expect(screen.getByText("Log Replication")).toBeInTheDocument();
    expect(screen.getByText("Safety Invariants")).toBeInTheDocument();

    expect(screen.getByText("Mastered")).toBeInTheDocument();
    expect(screen.getByText("Partial")).toBeInTheDocument();
    expect(screen.getByText("Missed")).toBeInTheDocument();

    expect(screen.getByText("Clearly articulated majority voting.")).toBeInTheDocument();
    expect(screen.getByText("Omitted follower rejection on term mismatch.")).toBeInTheDocument();
    expect(screen.getByText("Did not explain commit rules.")).toBeInTheDocument();
  });

  it("displays Continue & Master Remaining when total_pillars > 0 and not mastered", () => {
    render(
      <EvaluationScorecard
        evaluation={mockRefinementEvaluation}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(
      screen.getByRole("button", { name: /Continue & Master Remaining/i }),
    ).toBeInTheDocument();
  });
});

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

describe("SessionHistory", () => {
  const mockSessions: TeachingSession[] = [
    {
      id: "sess-active-1",
      source_id: "src-1",
      source_title: "How Raft Consensus Works",
      domain: "tech",
      status: "active",
      comprehension_stage: "probing_mechanisms",
      overall_score: null,
      xp_awarded: 0,
      created_at: "2026-11-12T10:00:00Z",
      updated_at: "2026-11-12T10:15:00Z",
    },
    {
      id: "sess-mastered-2",
      source_id: "src-2",
      source_title: "Neural Networks and Backpropagation",
      domain: "science",
      status: "completed",
      comprehension_stage: "ready_for_evaluation",
      overall_score: 85,
      xp_awarded: 135,
      created_at: "2026-11-11T09:00:00Z",
      updated_at: "2026-11-11T09:30:00Z",
    },
    {
      id: "sess-evaluated-3",
      source_id: "src-3",
      source_title: "Market Failures & Externalities",
      domain: "economics",
      status: "completed",
      comprehension_stage: "ready_for_evaluation",
      overall_score: 62,
      xp_awarded: 62,
      created_at: "2026-11-10T08:00:00Z",
      updated_at: "2026-11-10T08:25:00Z",
    },
  ];

  it("renders active, mastered, and evaluated session cards with badges", async () => {
    vi.spyOn(sessionsApi, "listSessions").mockResolvedValue({
      items: mockSessions,
      pagination: { limit: 20, offset: 0, has_more: false },
    });

    renderWithClient(<SessionHistory onSelectSession={vi.fn()} onBrowseFeed={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("How Raft Consensus Works")).toBeInTheDocument();
      expect(screen.getByText("Neural Networks and Backpropagation")).toBeInTheDocument();
      expect(screen.getByText("Market Failures & Externalities")).toBeInTheDocument();
    });

    expect(screen.getByText(/In Progress • probing mechanisms/i)).toBeInTheDocument();
    expect(screen.getByText(/Mastered • 85\/100/i)).toBeInTheDocument();
    expect(screen.getByText(/Evaluated • 62\/100/i)).toBeInTheDocument();
    expect(screen.getByText("+135 XP")).toBeInTheDocument();
  });

  it("triggers onSelectSession with active session when Resume Session is clicked", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();

    vi.spyOn(sessionsApi, "listSessions").mockResolvedValue({
      items: mockSessions,
      pagination: { limit: 20, offset: 0, has_more: false },
    });

    renderWithClient(<SessionHistory onSelectSession={onSelect} onBrowseFeed={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("How Raft Consensus Works")).toBeInTheDocument();
    });

    const resumeBtn = screen.getByRole("button", { name: /Resume Session/i });
    await user.click(resumeBtn);

    expect(onSelect).toHaveBeenCalledWith(mockSessions[0]);
  });

  it("triggers onSelectSession with completed session when View Evaluation is clicked", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();

    vi.spyOn(sessionsApi, "listSessions").mockResolvedValue({
      items: mockSessions,
      pagination: { limit: 20, offset: 0, has_more: false },
    });

    renderWithClient(<SessionHistory onSelectSession={onSelect} onBrowseFeed={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("Neural Networks and Backpropagation")).toBeInTheDocument();
    });

    const viewEvalBtns = screen.getAllByRole("button", { name: /View Evaluation/i });
    await user.click(viewEvalBtns[0]);

    expect(onSelect).toHaveBeenCalledWith(mockSessions[1]);
  });

  it("renders empty state and calls onBrowseFeed when no sessions exist", async () => {
    const user = userEvent.setup();
    const onBrowse = vi.fn();

    vi.spyOn(sessionsApi, "listSessions").mockResolvedValue({
      items: [],
      pagination: { limit: 20, offset: 0, has_more: false },
    });

    renderWithClient(<SessionHistory onSelectSession={vi.fn()} onBrowseFeed={onBrowse} />);

    await waitFor(() => {
      expect(screen.getByText("No Teaching Sessions Yet")).toBeInTheDocument();
    });

    const browseBtn = screen.getByRole("button", { name: /Browse Curated Feed/i });
    await user.click(browseBtn);

    expect(onBrowse).toHaveBeenCalledTimes(1);
  });

  it("renders completed session with user profile level and allows toggling to Socratic dialogue and back", async () => {
    const user = userEvent.setup();
    const completedSession: TeachingSessionDetail = {
      ...MOCK_SESSION,
      status: "completed",
      overall_score: 85,
      accuracy_score: 85,
      clarity_score: 80,
      jargon_simplicity_score: 85,
      completeness_score: 85,
      covered_points: ["Raft consensus mechanism", "Leader election"],
      missed_points: [],
      feedback_summary: "Clear plain language explanation.",
      xp_awarded: 135,
      evaluated_at: "2026-11-10T00:10:00Z",
    };

    const mockProfile: UserProfileResponse = {
      owner_subject: "user-123",
      student_level: 4,
      xp: 900,
      streak_days: 3,
      sessions_completed: 6,
      concepts_mastered: 2,
      xp_to_next_level: 100,
    };

    render(
      <TeachingStudio
        initialSession={completedSession}
        onBack={vi.fn()}
        userProfile={mockProfile}
      />,
    );

    // Verify EvaluationScorecard renders with Level 4
    expect(screen.getByText("Level 4")).toBeInTheDocument();
    expect(screen.getByText("+135 XP")).toBeInTheDocument();

    // Toggle to Socratic transcript / dialogue
    const viewDialogueBtn = screen.getByRole("button", { name: /View Socratic Dialogue/i });
    await user.click(viewDialogueBtn);

    // Should now show dialogue with student turn
    expect(screen.getByText(/Hi! I'm your student for today/i)).toBeInTheDocument();

    // Toggle back to Scorecard via the top header button
    const viewScorecardBtn = screen.getByRole("button", { name: /View Scorecard/i });
    await user.click(viewScorecardBtn);

    // Back to Scorecard with Level 4
    expect(screen.getByText("Level 4")).toBeInTheDocument();
  });

  it("calls createSession and triggers onProfileRefresh when Retry Teaching is clicked on EvaluationScorecard", async () => {
    const user = userEvent.setup();
    const completedSession: TeachingSessionDetail = {
      ...MOCK_SESSION,
      status: "completed",
      overall_score: 85,
      accuracy_score: 85,
      clarity_score: 80,
      jargon_simplicity_score: 85,
      completeness_score: 85,
      covered_points: ["Raft consensus mechanism"],
      missed_points: [],
      feedback_summary: "Clear plain language explanation.",
      xp_awarded: 135,
      evaluated_at: "2026-11-10T00:10:00Z",
    };

    const newMockSession: TeachingSessionDetail = {
      ...MOCK_SESSION,
      id: "33333333-3333-3333-3333-333333333333",
      status: "active",
      comprehension_stage: "confused",
      overall_score: null,
      turns: [
        {
          id: "turn-new-1",
          role: "student",
          content: "Let's try again! What is this concept about?",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 1,
          created_at: "2026-11-10T00:15:00Z",
        },
      ],
    };

    const createSessionSpy = vi
      .spyOn(sessionsApi, "createSession")
      .mockResolvedValue(newMockSession);
    const onProfileRefresh = vi.fn();

    render(
      <TeachingStudio
        initialSession={completedSession}
        onBack={vi.fn()}
        onProfileRefresh={onProfileRefresh}
      />,
    );

    const retryBtn = screen.getByRole("button", { name: /Retry Teaching/i });
    await user.click(retryBtn);

    await waitFor(() => {
      expect(createSessionSpy).toHaveBeenCalledWith(
        "mock-test-jwt-token",
        completedSession.source_id,
      );
      expect(onProfileRefresh).toHaveBeenCalledTimes(1);
    });

    await waitFor(() => {
      expect(screen.getByText(/Let's try again! What is this concept about/i)).toBeInTheDocument();
    });
  });
});
