import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import type { SessionTurn, TeachingSessionDetail } from "../api/sessions-api";
import { ChatDialogue } from "./chat-dialogue";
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
    expect(screen.getByText("Unexplained Jargon Detected")).toBeInTheDocument();
    expect(screen.getByText("consensus")).toBeInTheDocument();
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
});
