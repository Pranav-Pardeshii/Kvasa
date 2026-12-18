import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";

import type {
  SessionEvaluationResponse,
  SessionTurn,
  TeachingSession,
  TeachingSessionDetail,
  VaultTelemetryResponse,
} from "../api/sessions-api";
import * as sessionsApi from "../api/sessions-api";
import { ChatDialogue } from "./chat-dialogue";
import { EvaluationScorecard } from "./evaluation-scorecard";
import { SessionHistory } from "./session-history";
import { StudentBrainMeter } from "./student-brain-meter";
import { StudioInput } from "./studio-input";
import { TeachingStudio } from "../pages/teaching-studio";

const MOCK_TELEMETRY: VaultTelemetryResponse = {
  owner_subject: "user-123",
  grounded_count: 1,
  synthesized_count: 1,
  forming_count: 1,
  misaligned_count: 0,
  total_synapses: 2,
  sessions_completed: 3,
};

const MOCK_SESSION: TeachingSessionDetail = {
  id: "22222222-2222-2222-2222-222222222222",
  source_id: "11111111-1111-1111-1111-111111111111",
  source_title: "How Distributed Consensus Works: The Core of Raft",
  domain: "tech",
  status: "active",
  comprehension_stage: "confused",
  covered_pillars_count: 0,
  total_pillars: 4,
  ready_to_verify: false,
  can_continue_in_session: true,
  missing_topic_hooks: [
    "identical replica state",
    "preventing election ties",
    "majority write agreement",
    "stale candidate rejection",
  ],
  flagged_tension: null,
  user_turn_count: 0,
  max_user_turns: 8,
  node_status: null,
  misconception_caught: null,
  unresolved_jargon: [],
  stress_test_passed: false,
  debrief_summary: null,
  pillar_verdicts: [],
  referenced_prior_node_ids: [],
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
  it("renders blind segmented progress bar without premature ready state when readyToVerify is false", () => {
    render(
      <StudentBrainMeter
        stage="probing_mechanisms"
        coveredPillarsCount={4}
        totalPillars={4}
        readyToVerify={false}
        onEvaluateClick={vi.fn()}
      />,
    );

    expect(screen.getByText("4 / 4")).toBeInTheDocument();
    expect(screen.getByText(/Core Mechanisms Solid/i)).toBeInTheDocument();
    // Must NOT prematurely say Ready to Verify when backend readyToVerify is false (e.g. stress-test pending)
    expect(screen.queryByRole("button", { name: /Finish & Verify/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Leader Election/i)).not.toBeInTheDocument();
  });

  it("renders Finish & Verify CTA only when readyToVerify is true", async () => {
    const user = userEvent.setup();
    const onEvaluate = vi.fn();

    render(
      <StudentBrainMeter
        stage="ready_for_evaluation"
        coveredPillarsCount={4}
        totalPillars={4}
        readyToVerify={true}
        onEvaluateClick={onEvaluate}
      />,
    );

    expect(screen.getByText("Ready to Verify")).toBeInTheDocument();
    const btn = screen.getByRole("button", { name: /Finish & Verify/i });
    await user.click(btn);
    expect(onEvaluate).toHaveBeenCalledTimes(1);
  });

  it("renders Forming and Mechanisms Verified without Ready to Verify when completed forming session is viewed", () => {
    render(
      <StudentBrainMeter
        stage="ready_for_evaluation"
        coveredPillarsCount={2}
        totalPillars={4}
        readyToVerify={true}
        sessionStatus="completed"
        nodeStatus="forming"
        onEvaluateClick={vi.fn()}
      />,
    );

    expect(screen.getByText("2 / 4")).toBeInTheDocument();
    expect(screen.getByText(/Mechanisms Verified/)).toBeInTheDocument();
    expect(screen.getByText("Forming")).toBeInTheDocument();
    expect(screen.queryByText(/Ready to Verify/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Finish & Verify/i })).not.toBeInTheDocument();
  });

  it("renders Grounded, Synthesized, Misaligned, and fallback Completed badges when completed", () => {
    const cases = [
      { nodeStatus: "grounded" as const, label: "Grounded" },
      { nodeStatus: "synthesized" as const, label: "Synthesized" },
      { nodeStatus: "misaligned" as const, label: "Misaligned" },
      { nodeStatus: null, label: "Completed" },
    ];

    for (const testCase of cases) {
      const { unmount } = render(
        <StudentBrainMeter
          stage="ready_for_evaluation"
          coveredPillarsCount={4}
          totalPillars={4}
          readyToVerify={false}
          sessionStatus="completed"
          nodeStatus={testCase.nodeStatus}
        />,
      );

      expect(screen.getByText(/Mechanisms Verified/)).toBeInTheDocument();
      expect(screen.getByText(testCase.label)).toBeInTheDocument();
      expect(screen.queryByText(/Ready to Verify/i)).not.toBeInTheDocument();
      unmount();
    }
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
    expect(screen.getByText("Voice")).toBeInTheDocument();
    expect(screen.getByText(/Flagged Jargon/i)).toBeInTheDocument();
  });

  it("does not invoke scrollIntoView on initial mount, only on new turns or generating start", () => {
    const scrollSpy = vi.fn();
    const originalScrollIntoView = Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView = scrollSpy;

    try {
      const { rerender } = render(<ChatDialogue turns={turns} isGenerating={false} />);
      expect(scrollSpy).not.toHaveBeenCalled();

      // Re-rendering without adding turns or starting generation does not scroll
      rerender(<ChatDialogue turns={[...turns]} isGenerating={false} />);
      expect(scrollSpy).not.toHaveBeenCalled();

      // Transitioning isGenerating to true triggers scrollIntoView
      rerender(<ChatDialogue turns={turns} isGenerating={true} />);
      expect(scrollSpy).toHaveBeenCalledTimes(1);

      // Adding a new turn triggers scrollIntoView again
      rerender(
        <ChatDialogue
          turns={[
            ...turns,
            {
              id: "t-4",
              role: "user",
              content: "Consensus means nodes agree on a single ordered log.",
              flagged_jargon: [],
              input_mode: "text",
              turn_order: 4,
              created_at: "2026-11-10T00:00:15Z",
            },
          ]}
          isGenerating={false}
        />,
      );
      expect(scrollSpy).toHaveBeenCalledTimes(2);
    } finally {
      Element.prototype.scrollIntoView = originalScrollIntoView;
    }
  });
});

describe("StudioInput", () => {
  it("allows typing and submitting an explanation and preserves text on rejection", async () => {
    const user = userEvent.setup();
    const onSendText = vi
      .fn()
      .mockRejectedValueOnce(new Error("503 Unavailable"))
      .mockResolvedValueOnce(undefined);

    render(<StudioInput onSendText={onSendText} onSendVoice={vi.fn()} />);

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    await user.type(textarea, "Think of consensus like friends voting on a movie.");
    const sendButton = screen.getByRole("button", { name: /Submit teaching explanation/i });
    await user.click(sendButton);

    expect(textarea).toHaveValue("Think of consensus like friends voting on a movie.");

    await user.click(sendButton);
    expect(onSendText).toHaveBeenCalledTimes(2);
  });
});

describe("TeachingStudio & Pre-Flight Checkpoint", () => {
  it("opens Pre-Flight Checkpoint Modal when Finish & Verify is clicked early and handles Keep Teaching (/nudge)", async () => {
    const user = userEvent.setup();
    const sessionWithOneTurn: TeachingSessionDetail = {
      ...MOCK_SESSION,
      covered_pillars_count: 2,
      total_pillars: 4,
      ready_to_verify: false,
      can_continue_in_session: true,
      missing_topic_hooks: ["majority write agreement", "stale candidate rejection"],
      flagged_tension: "Unexplained terms: quorum",
      turns: [
        ...MOCK_SESSION.turns,
        {
          id: "turn-2",
          role: "user",
          content: "Every server runs the same commands and elects a leader with timers.",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 2,
          created_at: "2026-11-10T00:00:05Z",
        },
      ],
    };

    const nudgeSpy = vi.spyOn(sessionsApi, "nudgeSession").mockResolvedValue({
      student_turn: {
        id: "turn-nudge-3",
        role: "student",
        content: "Before we wrap up, how does majority write agreement work?",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 3,
        created_at: "2026-11-10T00:00:10Z",
      },
      ready_to_verify: false,
      missing_topic_hooks: ["majority write agreement", "stale candidate rejection"],
      flagged_tension: "Unexplained terms: quorum",
      can_continue_in_session: true,
    });

    render(<TeachingStudio initialSession={sessionWithOneTurn} onBack={vi.fn()} />);

    const finishBtn = screen.getByRole("button", { name: /Finish & Verify/i });
    await user.click(finishBtn);

    // Pre-Flight Modal opens instantly showing hooks & tension
    const dialog = screen.getByRole("dialog", { name: /Pre-Flight Check/i });
    expect(dialog).toBeInTheDocument();
    expect(screen.getByText(/2 of 4/i)).toBeInTheDocument();
    expect(screen.getByText("majority write agreement")).toBeInTheDocument();
    expect(screen.getByText("stale candidate rejection")).toBeInTheDocument();
    expect(screen.getByText("Unexplained terms: quorum")).toBeInTheDocument();

    // Click Keep Teaching -> calls /nudge and appends Student's targeted question
    await user.click(screen.getByRole("button", { name: /Keep Teaching/i }));

    await waitFor(() => {
      expect(nudgeSpy).toHaveBeenCalledWith("mock-test-jwt-token", sessionWithOneTurn.id);
      expect(
        screen.getByText("Before we wrap up, how does majority write agreement work?"),
      ).toBeInTheDocument();
    });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    nudgeSpy.mockRestore();
  });

  it("reveals Epistemic Debrief when End Session & Reveal Debrief is clicked in Pre-Flight Modal", async () => {
    const user = userEvent.setup();
    const sessionWithOneTurn: TeachingSessionDetail = {
      ...MOCK_SESSION,
      covered_pillars_count: 1,
      total_pillars: 4,
      ready_to_verify: false,
      can_continue_in_session: true,
      missing_topic_hooks: ["preventing election ties"],
      turns: [
        ...MOCK_SESSION.turns,
        {
          id: "turn-2",
          role: "user",
          content: "Every node executes identical log commands.",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 2,
          created_at: "2026-11-10T00:00:05Z",
        },
      ],
    };

    const evalSpy = vi.spyOn(sessionsApi, "evaluateSession").mockResolvedValue({
      session_id: sessionWithOneTurn.id,
      source_id: sessionWithOneTurn.source_id,
      status: "completed",
      node_status: "forming",
      grounded: false,
      misconception_caught: null,
      unresolved_jargon: [],
      stress_test_passed: false,
      debrief_summary: "First pillar solid; three causal mechanisms remain.",
      evaluated_at: "2026-11-10T00:05:00Z",
      covered_pillars_count: 1,
      total_pillars: 4,
      newly_verified_pillars_count: 1,
      pillar_verdicts: [
        {
          pillar_index: 0,
          pillar_name: "State Machine Replication",
          status: "solid",
          evidence_quote: "Every node executes identical log commands.",
          gap_note: "Verified.",
        },
      ],
      referenced_prior_node_ids: [],
      vault_telemetry: MOCK_TELEMETRY,
    });

    render(
      <TeachingStudio
        initialSession={sessionWithOneTurn}
        onBack={vi.fn()}
        onReReadSource={vi.fn()}
      />,
    );

    await user.click(screen.getByRole("button", { name: /Finish & Verify/i }));
    await user.click(screen.getByRole("button", { name: /End Session & Reveal Debrief/i }));

    await waitFor(() => {
      expect(evalSpy).toHaveBeenCalledWith("mock-test-jwt-token", sessionWithOneTurn.id);
      expect(screen.getByText(/Model Forming/i)).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /Re-read Source & Continue/i })).toBeInTheDocument();
    evalSpy.mockRestore();
  });

  it("closes Pre-Flight Checkpoint Modal when Escape key is pressed", async () => {
    const user = userEvent.setup();
    const sessionWithOneTurn: TeachingSessionDetail = {
      ...MOCK_SESSION,
      covered_pillars_count: 1,
      total_pillars: 4,
      ready_to_verify: false,
      can_continue_in_session: true,
      missing_topic_hooks: ["preventing election ties"],
      turns: [
        ...MOCK_SESSION.turns,
        {
          id: "turn-2",
          role: "user",
          content: "Every node executes identical log commands.",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 2,
          created_at: "2026-11-10T00:00:05Z",
        },
      ],
    };

    render(<TeachingStudio initialSession={sessionWithOneTurn} onBack={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: /Finish & Verify/i }));
    expect(screen.getByRole("dialog", { name: /Pre-Flight Check/i })).toBeInTheDocument();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog", { name: /Pre-Flight Check/i })).not.toBeInTheDocument();
  });

  it("appends optimistic user turn immediately, clears input, and restores draft on rejection", async () => {
    const user = userEvent.setup();
    let rejectFirst!: (reason?: unknown) => void;
    let resolveSecond!: (value: sessionsApi.TurnExchange) => void;

    const submitSpy = vi
      .spyOn(sessionsApi, "submitTurn")
      .mockImplementationOnce(
        () =>
          new Promise((_, reject) => {
            rejectFirst = reject;
          }),
      )
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            resolveSecond = resolve;
          }),
      );

    render(<TeachingStudio initialSession={MOCK_SESSION} onBack={vi.fn()} />);

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    await user.type(textarea, "Nodes stay aligned via an append-only log.");
    await user.click(screen.getByRole("button", { name: /Submit teaching explanation/i }));

    const dialogueLog = screen.getByRole("log", { name: /Teaching dialogue session/i });

    // Optimistic turn appears immediately in the dialogue log and textarea is cleared while request is pending
    expect(
      within(dialogueLog).getByText("Nodes stay aligned via an append-only log."),
    ).toBeInTheDocument();
    expect(textarea).toHaveValue("");
    expect(screen.getByText(/Student AI is formulating a Socratic response/i)).toBeInTheDocument();

    // Rejection removes optimistic turn from dialogue log, shows error, and restores draft text
    rejectFirst(new Error("Upstream Groq timeout"));
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Upstream Groq timeout");
    });
    expect(
      within(dialogueLog).queryByText("Nodes stay aligned via an append-only log."),
    ).not.toBeInTheDocument();
    expect(textarea).toHaveValue("Nodes stay aligned via an append-only log.");

    // Second submit succeeds and replaces optimistic turn with confirmed turns
    await user.click(screen.getByRole("button", { name: /Submit teaching explanation/i }));
    expect(
      within(dialogueLog).getByText("Nodes stay aligned via an append-only log."),
    ).toBeInTheDocument();

    resolveSecond({
      user_turn: {
        id: "confirmed-user-2",
        role: "user",
        content: "Nodes stay aligned via an append-only log.",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 2,
        created_at: "2026-11-10T00:00:05Z",
      },
      student_turn: {
        id: "confirmed-student-3",
        role: "student",
        content: "Got it! How do they pick who writes to that log?",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 3,
        created_at: "2026-11-10T00:00:06Z",
      },
      comprehension_stage: "grasping_basics",
      covered_pillars_count: 1,
      total_pillars: 4,
      ready_to_verify: false,
      missing_topic_hooks: ["preventing election ties"],
      flagged_tension: null,
      can_continue_in_session: true,
      user_turn_count: 1,
      max_user_turns: 8,
      stress_test_passed: false,
    });

    await waitFor(() => {
      expect(
        screen.getByText("Got it! How do they pick who writes to that log?"),
      ).toBeInTheDocument();
    });
    submitSpy.mockRestore();
  });

  it("does not wipe active turns when vaultTelemetry updates on rerender", async () => {
    const user = userEvent.setup();
    const submitSpy = vi.spyOn(sessionsApi, "submitTurn").mockResolvedValue({
      user_turn: {
        id: "user-turn-2",
        role: "user",
        content: "Leader sends heartbeats to maintain authority.",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 2,
        created_at: "2026-11-10T00:00:05Z",
      },
      student_turn: {
        id: "student-turn-3",
        role: "student",
        content: "What happens if a heartbeat is missed?",
        flagged_jargon: [],
        input_mode: "text",
        turn_order: 3,
        created_at: "2026-11-10T00:00:06Z",
      },
      comprehension_stage: "grasping_basics",
      covered_pillars_count: 1,
      total_pillars: 4,
      ready_to_verify: false,
      missing_topic_hooks: [],
      flagged_tension: null,
      can_continue_in_session: true,
      user_turn_count: 1,
      max_user_turns: 8,
      stress_test_passed: false,
    });

    const { rerender } = render(
      <TeachingStudio
        initialSession={MOCK_SESSION}
        vaultTelemetry={MOCK_TELEMETRY}
        onBack={vi.fn()}
      />,
    );

    const textarea = screen.getByLabelText(/Teacher explanation input/i);
    await user.type(textarea, "Leader sends heartbeats to maintain authority.");
    await user.click(screen.getByRole("button", { name: /Submit teaching explanation/i }));

    await waitFor(() => {
      expect(screen.getByText("What happens if a heartbeat is missed?")).toBeInTheDocument();
    });

    // Rerender with a new vaultTelemetry object reference (simulating background React Query refetch)
    rerender(
      <TeachingStudio
        initialSession={MOCK_SESSION}
        vaultTelemetry={{ ...MOCK_TELEMETRY, sessions_completed: 4 }}
        onBack={vi.fn()}
      />,
    );

    expect(screen.getByText("Leader sends heartbeats to maintain authority.")).toBeInTheDocument();
    expect(screen.getByText("What happens if a heartbeat is missed?")).toBeInTheDocument();
    submitSpy.mockRestore();
  });

  it("starts a fresh session via New Chat button with resumeActive: false", async () => {
    const user = userEvent.setup();
    const sessionWithOneTurn: TeachingSessionDetail = {
      ...MOCK_SESSION,
      turns: [
        ...MOCK_SESSION.turns,
        {
          id: "turn-2",
          role: "user",
          content: "Old attempt explanation.",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 2,
          created_at: "2026-11-10T00:00:05Z",
        },
      ],
    };

    const freshSession: TeachingSessionDetail = {
      ...MOCK_SESSION,
      id: "33333333-3333-3333-3333-333333333333",
      turns: [
        {
          id: "fresh-turn-1",
          role: "student",
          content: "Fresh attempt! What is this concept about?",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 1,
          created_at: "2026-11-10T01:00:00Z",
        },
      ],
    };

    const createSpy = vi.spyOn(sessionsApi, "createSession").mockResolvedValue(freshSession);
    const onProfileRefresh = vi.fn();

    render(
      <TeachingStudio
        initialSession={sessionWithOneTurn}
        onBack={vi.fn()}
        onProfileRefresh={onProfileRefresh}
      />,
    );

    await user.click(screen.getByRole("button", { name: /New Chat/i }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith("mock-test-jwt-token", MOCK_SESSION.source_id, {
        resumeActive: false,
      });
      expect(screen.getByText("Fresh attempt! What is this concept about?")).toBeInTheDocument();
    });
    expect(screen.queryByText("Old attempt explanation.")).not.toBeInTheDocument();
    expect(onProfileRefresh).toHaveBeenCalledTimes(1);
    createSpy.mockRestore();
  });

  it("replaces StudioInput with turn-budget notice and Finish & Verify button when can_continue_in_session is false", () => {
    const exhaustedSession: TeachingSessionDetail = {
      ...MOCK_SESSION,
      status: "active",
      can_continue_in_session: false,
      turns: [
        ...MOCK_SESSION.turns,
        {
          id: "turn-2",
          role: "user",
          content: "Final explanation.",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 2,
          created_at: "2026-11-10T00:00:05Z",
        },
      ],
    };

    render(<TeachingStudio initialSession={exhaustedSession} onBack={vi.fn()} />);

    expect(screen.queryByLabelText(/Teacher explanation input/i)).not.toBeInTheDocument();
    const notice = screen.getByRole("status");
    expect(notice).toHaveTextContent(
      /Turn budget reached — click Finish & Verify to lock your session and view your debrief\./i,
    );
    expect(within(notice).getByRole("button", { name: /Finish & Verify/i })).toBeEnabled();
  });

  it("renders Forming and Mechanisms Verified in header meter when viewing dialogue of completed forming session", async () => {
    const user = userEvent.setup();
    const completedFormingSession: TeachingSessionDetail = {
      ...MOCK_SESSION,
      status: "completed",
      comprehension_stage: "ready_for_evaluation",
      node_status: "forming",
      covered_pillars_count: 2,
      total_pillars: 4,
      ready_to_verify: true,
      debrief_summary: "Two mechanisms verified; two remain.",
      evaluated_at: "2026-11-10T00:10:00Z",
      pillar_verdicts: [
        {
          pillar_index: 0,
          pillar_name: "State Machine Replication",
          status: "solid",
          evidence_quote: "Every server runs the same commands.",
          gap_note: "Verified.",
        },
        {
          pillar_index: 1,
          pillar_name: "Leader Election",
          status: "solid",
          evidence_quote: "Randomized timeouts break ties.",
          gap_note: "Verified.",
        },
      ],
    };

    render(<TeachingStudio initialSession={completedFormingSession} onBack={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: /View Socratic Dialogue/i }));

    const meter = screen.getByRole("region", { name: /Student Brain Meter/i });
    expect(within(meter).getByText("2 / 4")).toBeInTheDocument();
    expect(within(meter).getByText(/Mechanisms Verified/)).toBeInTheDocument();
    expect(within(meter).getByText("Forming")).toBeInTheDocument();
    expect(within(meter).queryByText(/Ready to Verify/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Finish & Verify/i })).not.toBeInTheDocument();
  });
});

describe("EvaluationScorecard (Epistemic Debrief)", () => {
  const mockGroundedEval: SessionEvaluationResponse = {
    session_id: "22222222-2222-2222-2222-222222222222",
    source_id: "11111111-1111-1111-1111-111111111111",
    status: "completed",
    node_status: "grounded",
    grounded: true,
    misconception_caught: null,
    unresolved_jargon: [],
    stress_test_passed: true,
    debrief_summary:
      "Your explanation demonstrated clear causal reasoning in plain language across all mechanisms.",
    evaluated_at: "2026-11-10T00:05:00Z",
    covered_pillars_count: 3,
    total_pillars: 3,
    newly_verified_pillars_count: 1,
    pillar_verdicts: [
      {
        pillar_index: 0,
        pillar_name: "State Machine Replication",
        status: "previously_verified",
        evidence_quote: null,
        gap_note: "Verified in an earlier teaching session.",
      },
      {
        pillar_index: 1,
        pillar_name: "Leader Election",
        status: "solid",
        evidence_quote: "Randomized timeouts stagger candidates so ties break quickly.",
        gap_note: "Clearly articulated election safety.",
      },
      {
        pillar_index: 2,
        pillar_name: "Log Replication",
        status: "solid",
        evidence_quote: "Commits wait for a majority of servers.",
        gap_note: "Explained quorum commits.",
      },
    ],
    referenced_prior_node_ids: [],
    vault_telemetry: MOCK_TELEMETRY,
  };

  it("renders zero percentage gauges, zero XP/Level text, 3 epistemic gate pills, and Mechanism Breakdown", () => {
    render(
      <EvaluationScorecard
        evaluation={mockGroundedEval}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
      />,
    );

    expect(screen.getByText("Model Grounded")).toBeInTheDocument();
    expect(screen.getByText("Misconception Check")).toBeInTheDocument();
    expect(screen.getByText("Plain Language Check")).toBeInTheDocument();
    expect(screen.getByText("Stress-Test Check")).toBeInTheDocument();
    expect(screen.getByText("Previously Verified")).toBeInTheDocument();
    expect(screen.getAllByText("Solid")).toHaveLength(2);
    expect(
      screen.getByText(/Randomized timeouts stagger candidates so ties break quickly/i),
    ).toBeInTheDocument();

    // Zero percentage gauges or XP/Level text
    expect(screen.queryByText(/\/100/)).not.toBeInTheDocument();
    expect(screen.queryByText(/\bXP\b/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Level \d+/i)).not.toBeInTheDocument();
  });

  it("renders Misconception Caught and Jargon Crutch gates when present", () => {
    const misalignedEval: SessionEvaluationResponse = {
      ...mockGroundedEval,
      node_status: "misaligned",
      grounded: false,
      misconception_caught: "Raft requires a majority, not 100% of cluster nodes.",
      unresolved_jargon: ["quorum"],
      stress_test_passed: false,
      pillar_verdicts: [
        {
          pillar_index: 0,
          pillar_name: "Leader Election",
          status: "shaky",
          evidence_quote: null,
          gap_note: "Confused majority with unanimous voting.",
        },
        {
          pillar_index: 1,
          pillar_name: "Log Replication",
          status: "untouched",
          evidence_quote: null,
          gap_note: "Not yet covered.",
        },
      ],
      total_pillars: 2,
    };

    render(
      <EvaluationScorecard
        evaluation={misalignedEval}
        onRetry={vi.fn()}
        onBackToFeed={vi.fn()}
        onReReadSource={vi.fn()}
      />,
    );

    expect(screen.getByText("Misconception Caught")).toBeInTheDocument();
    expect(
      screen.getByText("Raft requires a majority, not 100% of cluster nodes."),
    ).toBeInTheDocument();
    expect(screen.getByText(/Unexplained terms: quorum/i)).toBeInTheDocument();
    expect(screen.getByText("Shaky")).toBeInTheDocument();
    expect(screen.getByText("Untouched")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Re-read Source & Continue/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Reinforce Remaining Gaps/i })).toBeInTheDocument();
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
      node_status: null,
      covered_pillars_count: 1,
      total_pillars: 4,
      created_at: "2026-11-12T10:00:00Z",
      updated_at: "2026-11-12T10:15:00Z",
    },
    {
      id: "sess-grounded-2",
      source_id: "src-2",
      source_title: "Write-Ahead Logging",
      domain: "tech",
      status: "completed",
      comprehension_stage: "ready_for_evaluation",
      node_status: "grounded",
      covered_pillars_count: 4,
      total_pillars: 4,
      created_at: "2026-11-11T09:00:00Z",
      updated_at: "2026-11-11T09:30:00Z",
    },
    {
      id: "sess-forming-3",
      source_id: "src-3",
      source_title: "The CAP Theorem",
      domain: "tech",
      status: "completed",
      comprehension_stage: "probing_mechanisms",
      node_status: "forming",
      covered_pillars_count: 2,
      total_pillars: 4,
      created_at: "2026-11-10T08:00:00Z",
      updated_at: "2026-11-10T08:25:00Z",
    },
  ];

  it("renders epistemic status pills and X/N Solid ratio without /100 or +XP", async () => {
    vi.spyOn(sessionsApi, "listSessions").mockResolvedValue({
      items: mockSessions,
      pagination: { limit: 20, offset: 0, has_more: false },
    });

    renderWithClient(<SessionHistory onSelectSession={vi.fn()} onBrowseFeed={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("How Raft Consensus Works")).toBeInTheDocument();
      expect(screen.getByText("Write-Ahead Logging")).toBeInTheDocument();
      expect(screen.getByText("The CAP Theorem")).toBeInTheDocument();
    });

    expect(screen.getByText("In Progress")).toBeInTheDocument();
    expect(screen.getByText("Grounded")).toBeInTheDocument();
    expect(screen.getByText("Forming")).toBeInTheDocument();
    expect(screen.getByText("4/4")).toBeInTheDocument();
    expect(screen.getByText("2/4")).toBeInTheDocument();

    expect(screen.queryByText(/\/100/)).not.toBeInTheDocument();
    expect(screen.queryByText(/XP/i)).not.toBeInTheDocument();
  });

  it("groups multiple sessions for the same source_id into one card with expandable earlier attempts", async () => {
    const user = userEvent.setup();
    const onSelectSession = vi.fn();
    const groupedSessions: TeachingSession[] = [
      {
        id: "sess-active-raft",
        source_id: "src-1",
        source_title: "How Raft Consensus Works",
        domain: "tech",
        status: "active",
        comprehension_stage: "probing_mechanisms",
        node_status: null,
        covered_pillars_count: 2,
        total_pillars: 4,
        created_at: "2026-11-12T10:00:00Z",
        updated_at: "2026-11-12T10:15:00Z",
      },
      {
        id: "sess-completed-raft-2",
        source_id: "src-1",
        source_title: "How Raft Consensus Works",
        domain: "tech",
        status: "completed",
        comprehension_stage: "ready_for_evaluation",
        node_status: "forming",
        covered_pillars_count: 2,
        total_pillars: 4,
        created_at: "2026-11-11T09:00:00Z",
        updated_at: "2026-11-11T09:20:00Z",
      },
      {
        id: "sess-completed-raft-1",
        source_id: "src-1",
        source_title: "How Raft Consensus Works",
        domain: "tech",
        status: "completed",
        comprehension_stage: "confused",
        node_status: "misaligned",
        covered_pillars_count: 1,
        total_pillars: 4,
        created_at: "2026-11-10T08:00:00Z",
        updated_at: "2026-11-10T08:15:00Z",
      },
      {
        id: "sess-wal",
        source_id: "src-2",
        source_title: "Write-Ahead Logging",
        domain: "tech",
        status: "completed",
        comprehension_stage: "ready_for_evaluation",
        node_status: "grounded",
        covered_pillars_count: 4,
        total_pillars: 4,
        created_at: "2026-11-09T09:00:00Z",
        updated_at: "2026-11-09T09:30:00Z",
      },
    ];

    const listSpy = vi.spyOn(sessionsApi, "listSessions").mockResolvedValue({
      items: groupedSessions,
      pagination: { limit: 100, offset: 0, has_more: false },
    });

    renderWithClient(<SessionHistory onSelectSession={onSelectSession} onBrowseFeed={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getAllByText("How Raft Consensus Works")).toHaveLength(1);
    });
    expect(listSpy).toHaveBeenCalledWith("mock-test-jwt-token", 0, 100);
    expect(screen.getAllByRole("article")).toHaveLength(2);

    const toggle = screen.getByRole("button", { name: /2 earlier attempts/i });
    expect(toggle).toHaveAttribute("aria-expanded", "false");

    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("Forming")).toBeInTheDocument();
    expect(screen.getByText("Misaligned")).toBeInTheDocument();

    const debriefButtons = screen.getAllByRole("button", { name: /View Debrief/i });
    await user.click(debriefButtons[0]);
    expect(onSelectSession).toHaveBeenCalledWith(groupedSessions[1]);

    listSpy.mockRestore();
  });
});
