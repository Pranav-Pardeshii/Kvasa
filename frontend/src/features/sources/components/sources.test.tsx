import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MotionConfig } from "motion/react";
import { createMemoryRouter, MemoryRouter, RouterProvider } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../../../app/router";
import * as sessionsApi from "../../sessions/api/sessions-api";
import { ThemeProvider } from "../../theme/theme-provider";
import * as sourcesApi from "../api/sources-api";
import type { CuratedSource } from "../api/sources-api";
import { SourcesPage } from "../pages/sources-page";
import { CuratedFeed } from "./curated-feed";
import { EditorialReader } from "./editorial-reader";
import { MySources } from "./my-sources";
import { SourceIngestForm } from "./source-ingest-form";

const mockAuth = {
  configured: true,
  loading: false,
  session: null as { access_token: string; user: { id: string; email: string } } | null,
  signIn: vi.fn(),
  signUp: vi.fn(),
  signOut: vi.fn(),
};

vi.mock("../../auth/auth-provider", () => ({
  useAuth: () => mockAuth,
}));

vi.mock("../api/sources-api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api/sources-api")>();
  return {
    ...actual,
    listCuratedSources: vi.fn().mockResolvedValue([]),
    listUserSources: vi.fn().mockResolvedValue({
      items: [],
      pagination: { limit: 20, offset: 0, has_more: false },
    }),
  };
});

vi.mock("../../sessions/api/sessions-api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../sessions/api/sessions-api")>();
  return {
    ...actual,
    getVaultTelemetry: vi.fn().mockResolvedValue({
      owner_subject: "user-123",
      grounded_count: 2,
      synthesized_count: 1,
      forming_count: 1,
      misaligned_count: 0,
      total_synapses: 3,
      sessions_completed: 4,
    }),
  };
});

function renderWithClient(ui: React.ReactElement, initialEntries: string[] = ["/"]) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return render(
    <MotionConfig reducedMotion="user">
      <ThemeProvider>
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
        </QueryClientProvider>
      </ThemeProvider>
    </MotionConfig>,
  );
}

function renderWithAppRouter(initialEntries: string[] = ["/feed"]) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  const router = createMemoryRouter(appRoutes, { initialEntries });
  return {
    router,
    ...render(
      <MotionConfig reducedMotion="user">
        <ThemeProvider>
          <QueryClientProvider client={queryClient}>
            <RouterProvider router={router} />
          </QueryClientProvider>
        </ThemeProvider>
      </MotionConfig>,
    ),
  };
}

const MOCK_ARTICLE: CuratedSource = {
  id: "11111111-1111-1111-1111-111111111111",
  title: "How Distributed Consensus Works: The Core of Raft",
  domain: "tech",
  content_markdown:
    "# How Distributed Consensus Works: The Core of Raft\n\n" +
    "Distributed systems must maintain consistent state across multiple machines. " +
    "Consensus algorithms solve this. Raft implements state machine replication through leader election, " +
    "log replication, and safety invariants.",
  url: "https://raft.github.io/raft.pdf",
  is_curated: true,
  created_at: "2026-11-10T00:00:00Z",
};

describe("SourceIngestForm", () => {
  it("validates empty URL input in URL mode", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(<SourceIngestForm onSubmit={onSubmit} />);

    await user.click(screen.getByRole("button", { name: /Ingest Source/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent("Please enter a valid article URL.");
  });

  it("submits valid public URL with domain", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(<SourceIngestForm onSubmit={onSubmit} />);

    await user.type(screen.getByLabelText(/Article URL/i), "https://example.com/consensus");
    await user.click(screen.getByRole("button", { name: /Ingest Source/i }));

    expect(onSubmit).toHaveBeenCalledWith({
      url: "https://example.com/consensus",
      domain: "tech",
    });
  });

  it("switches to Markdown mode and enforces title and minimum length", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(<SourceIngestForm onSubmit={onSubmit} />);

    // Click tab to switch to raw markdown
    await user.click(screen.getByRole("tab", { name: /Raw Markdown Fallback/i }));

    // Try submitting empty
    await user.click(screen.getByRole("button", { name: /Ingest Source/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent("Please provide a title for this source.");

    // Fill title but too short content
    await user.type(screen.getByLabelText(/Article Title/i), "My Custom Note");
    await user.type(screen.getByLabelText(/Content Markdown/i), "Short note");
    await user.click(screen.getByRole("button", { name: /Ingest Source/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Content markdown must be at least 50 characters long.",
    );

    // Fill adequate content
    await user.type(
      screen.getByLabelText(/Content Markdown/i),
      " with detailed causal explanations and adequate length to pass validation.",
    );
    await user.click(screen.getByRole("button", { name: /Ingest Source/i }));

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        title: "My Custom Note",
        domain: "tech",
      }),
    );
  });

  it("disables submission and shows loading state while busy", () => {
    const onSubmit = vi.fn();
    render(<SourceIngestForm onSubmit={onSubmit} busy={true} />);

    expect(screen.getByRole("button", { name: /Extracting Rubric & Ingesting/i })).toBeDisabled();
  });

  it("swallows rejected onSubmit promises without emitting unhandled rejections", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValue(new Error("SSRF blocked"));
    const unhandled = vi.fn();
    window.addEventListener("unhandledrejection", unhandled);

    try {
      render(<SourceIngestForm onSubmit={onSubmit} error="SSRF blocked" />);
      await user.type(screen.getByLabelText(/Article URL/i), "http://localhost:8000/test");
      await user.click(screen.getByRole("button", { name: /Ingest Source/i }));

      await waitFor(() => {
        expect(onSubmit).toHaveBeenCalledTimes(1);
      });
      expect(screen.getByRole("alert")).toHaveTextContent("SSRF blocked");
      expect(unhandled).not.toHaveBeenCalled();
    } finally {
      window.removeEventListener("unhandledrejection", unhandled);
    }
  });
});

describe("CuratedFeed", () => {
  it("renders curated article cards and domain filter buttons", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const onDomainChange = vi.fn();

    render(
      <CuratedFeed
        articles={[MOCK_ARTICLE]}
        loading={false}
        selectedDomain="all"
        onSelectArticle={onSelect}
        onDomainChange={onDomainChange}
      />,
    );

    expect(
      screen.getByText("How Distributed Consensus Works: The Core of Raft"),
    ).toBeInTheDocument();
    expect(screen.getByText("tech")).toBeInTheDocument();

    // Click a domain filter pill
    await user.click(screen.getByRole("button", { name: "Science" }));
    expect(onDomainChange).toHaveBeenCalledWith("science");

    // Click Read & Teach button
    await user.click(screen.getByRole("button", { name: /Read & Teach/i }));
    expect(onSelect).toHaveBeenCalledWith(MOCK_ARTICLE);
  });

  it("renders explicit error alert with Retry button instead of empty state when error is passed", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();

    render(
      <CuratedFeed
        articles={[]}
        loading={false}
        error={new Error("Feed network error")}
        onRetry={onRetry}
        selectedDomain="all"
        onSelectArticle={vi.fn()}
        onDomainChange={vi.fn()}
      />,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Failed to load curated articles");
    expect(alert).toHaveTextContent("Feed network error");
    expect(screen.queryByText(/No curated articles found/i)).not.toBeInTheDocument();

    await user.click(within(alert).getByRole("button", { name: /Retry/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe("MySources", () => {
  it("renders explicit error alert with Retry button instead of empty state when error is passed", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();

    render(
      <MySources
        sourceList={undefined}
        loading={false}
        error={new Error("Library network error")}
        onRetry={onRetry}
        onSelectSource={vi.fn()}
        onDeleteSource={vi.fn()}
        onNavigateIngest={vi.fn()}
        offset={0}
        onOffsetChange={vi.fn()}
        pageSize={20}
      />,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Failed to load your sources");
    expect(alert).toHaveTextContent("Library network error");
    expect(
      screen.queryByText(/You haven't ingested any custom sources yet/i),
    ).not.toBeInTheDocument();

    await user.click(within(alert).getByRole("button", { name: /Retry/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe("EditorialReader", () => {
  it("renders the article, back button, and single bottom Teach this Concept CTA", async () => {
    const user = userEvent.setup();
    const onBack = vi.fn();
    const onStartTeaching = vi.fn();

    render(
      <EditorialReader article={MOCK_ARTICLE} onBack={onBack} onStartTeaching={onStartTeaching} />,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "How Distributed Consensus Works: The Core of Raft",
    );

    // Click back to feed
    await user.click(screen.getByRole("button", { name: /Back to Feed/i }));
    expect(onBack).toHaveBeenCalled();

    // Click single bottom teach button
    const teachButtons = screen.getAllByRole("button", { name: /Teach this Concept/i });
    expect(teachButtons).toHaveLength(1);
    await user.click(teachButtons[0]);
    expect(onStartTeaching).toHaveBeenCalledWith(MOCK_ARTICLE);
  });

  it("renders **bold** as <strong> without raw ** asterisks", () => {
    const articleWithBold: CuratedSource = {
      ...MOCK_ARTICLE,
      content_markdown: "Raft implements **leader election** and consensus.",
    };

    render(
      <EditorialReader article={articleWithBold} onBack={vi.fn()} onStartTeaching={vi.fn()} />,
    );

    const strongEl = screen.getByText("leader election");
    expect(strongEl.tagName).toBe("STRONG");
    expect(screen.queryByText(/\*\*leader election\*\*/)).not.toBeInTheDocument();
  });

  it("disables Teach CTA with loading state when startingSession is true and shows startError alert", () => {
    const { rerender } = render(
      <EditorialReader
        article={MOCK_ARTICLE}
        onBack={vi.fn()}
        onStartTeaching={vi.fn()}
        startingSession={true}
      />,
    );

    const startingBtn = screen.getByRole("button", { name: /Starting Studio/i });
    expect(startingBtn).toBeDisabled();

    rerender(
      <EditorialReader
        article={MOCK_ARTICLE}
        onBack={vi.fn()}
        onStartTeaching={vi.fn()}
        startingSession={false}
        startError="Could not initialize teaching session."
      />,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Could not initialize teaching session.");
    expect(screen.getByRole("button", { name: /Teach this Concept/i })).toBeEnabled();
  });

  it("renders Markdown tables and horizontal rules cleanly", () => {
    const articleWithTable: CuratedSource = {
      ...MOCK_ARTICLE,
      content_markdown:
        "Intro paragraph.\n\n---\n\n| Role | Responsibility |\n| --- | --- |\n| Leader | **Appends** entries |\n| Follower | Replicates *logs* |",
    };

    const { container } = render(
      <EditorialReader article={articleWithTable} onBack={vi.fn()} onStartTeaching={vi.fn()} />,
    );

    expect(container.querySelector("hr")).toBeInTheDocument();
    const table = screen.getByRole("table");
    expect(within(table).getByRole("columnheader", { name: "Role" })).toBeInTheDocument();
    expect(within(table).getByRole("columnheader", { name: "Responsibility" })).toBeInTheDocument();
    expect(within(table).getByRole("cell", { name: "Leader" })).toBeInTheDocument();
    expect(within(table).getByRole("cell", { name: "Appends entries" })).toBeInTheDocument();
    expect(within(table).getByText("Appends").tagName).toBe("STRONG");
    expect(within(table).getByText("logs").tagName).toBe("EM");
  });
});

describe("SourcesPage", () => {
  beforeEach(() => {
    window.localStorage.removeItem("kvasa-theme");
    document.documentElement.removeAttribute("data-theme");
    vi.clearAllMocks();
  });

  it("renders a single <h1> and zero eyebrow labels when unauthenticated", () => {
    mockAuth.session = null;
    renderWithClient(<SourcesPage />);

    const h1Headings = screen.getAllByRole("heading", { level: 1 });
    expect(h1Headings).toHaveLength(1);
    expect(h1Headings[0]).toHaveTextContent("Kvasa");

    // Zero eyebrow labels above headings
    expect(screen.queryByText(/Cognitive Studio Access/i)).not.toBeInTheDocument();
  });

  it("renders 4 top-level tabs without an Ingest Source tab when authenticated", () => {
    mockAuth.session = {
      access_token: "mock-token",
      user: { id: "user-123", email: "user@example.com" },
    };

    renderWithClient(<SourcesPage />);

    const primaryNav = screen.getByRole("navigation", { name: /Primary Navigation/i });
    expect(within(primaryNav).getByRole("button", { name: "Feed" })).toBeInTheDocument();
    expect(within(primaryNav).getByRole("button", { name: "Library" })).toBeInTheDocument();
    expect(within(primaryNav).getByRole("button", { name: "Graph" })).toBeInTheDocument();
    expect(within(primaryNav).getByRole("button", { name: "History" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Ingest Source/i })).not.toBeInTheDocument();
  });

  it("opens top-right Account menu Radix Popover with email, calm Vault Telemetry, and Sign out", async () => {
    const user = userEvent.setup();
    mockAuth.session = {
      access_token: "mock-token",
      user: { id: "user-123", email: "user@example.com" },
    };

    renderWithClient(<SourcesPage />);

    const accountBtn = screen.getByRole("button", { name: /Account menu/i });
    await user.click(accountBtn);

    expect(await screen.findByText("user@example.com")).toBeInTheDocument();
    const telemetry = await screen.findByLabelText("Vault Telemetry");
    expect(within(telemetry).getByText(/Grounded/i)).toBeInTheDocument();
    expect(within(telemetry).getByText(/Forming/i)).toBeInTheDocument();
    expect(within(telemetry).getByText(/Synapses/i)).toBeInTheDocument();
    expect(screen.queryByText(/\bXP\b/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/\bLVL\b/i)).not.toBeInTheDocument();

    const signOutBtn = screen.getByRole("button", { name: /Sign out/i });
    await user.click(signOutBtn);
    expect(mockAuth.signOut).toHaveBeenCalledTimes(1);
  });

  it("toggles universal Linen / Nocturne theme and persists to localStorage", async () => {
    const user = userEvent.setup();
    mockAuth.session = {
      access_token: "mock-token",
      user: { id: "user-123", email: "user@example.com" },
    };

    renderWithClient(<SourcesPage />);

    expect(document.documentElement.getAttribute("data-theme")).toBe("linen");

    const nocturneBtn = screen.getByRole("button", { name: "Nocturne" });
    const linenBtn = screen.getByRole("button", { name: "Linen" });
    expect(linenBtn).toHaveAttribute("aria-pressed", "true");
    expect(nocturneBtn).toHaveAttribute("aria-pressed", "false");

    await user.click(nocturneBtn);
    expect(document.documentElement.getAttribute("data-theme")).toBe("nocturne");
    expect(window.localStorage.getItem("kvasa-theme")).toBe("nocturne");
    expect(nocturneBtn).toHaveAttribute("aria-pressed", "true");

    await user.click(linenBtn);
    expect(document.documentElement.getAttribute("data-theme")).toBe("linen");
    expect(window.localStorage.getItem("kvasa-theme")).toBe("linen");
    expect(linenBtn).toHaveAttribute("aria-pressed", "true");
  });

  it("navigates between /feed, /read/:sourceId, and /studio/:sessionId via routes", async () => {
    const user = userEvent.setup();
    mockAuth.session = {
      access_token: "mock-token",
      user: { id: "user-123", email: "user@example.com" },
    };

    vi.mocked(sourcesApi.listCuratedSources).mockResolvedValue([MOCK_ARTICLE]);
    const getSourceDetailSpy = vi
      .spyOn(sourcesApi, "getSourceDetail")
      .mockResolvedValue({ ...MOCK_ARTICLE, updated_at: MOCK_ARTICLE.created_at });
    const mockStudioSession: sessionsApi.TeachingSessionDetail = {
      id: "22222222-2222-2222-2222-222222222222",
      source_id: MOCK_ARTICLE.id,
      source_title: MOCK_ARTICLE.title,
      domain: MOCK_ARTICLE.domain,
      status: "active",
      comprehension_stage: "confused",
      covered_pillars_count: 0,
      total_pillars: 3,
      ready_to_verify: false,
      can_continue_in_session: true,
      missing_topic_hooks: [],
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
          content: "Hi! Explain Raft to me in plain words.",
          flagged_jargon: [],
          input_mode: "text",
          turn_order: 1,
          created_at: "2026-11-10T00:00:01Z",
        },
      ],
    };
    const createSessionSpy = vi
      .spyOn(sessionsApi, "createSession")
      .mockResolvedValue(mockStudioSession);
    const getSessionSpy = vi.spyOn(sessionsApi, "getSession").mockResolvedValue(mockStudioSession);

    const { router } = renderWithAppRouter(["/feed"]);

    await waitFor(() => {
      expect(screen.getByText(MOCK_ARTICLE.title)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Read & Teach/i }));

    await waitFor(() => {
      expect(router.state.location.pathname).toBe(`/read/${MOCK_ARTICLE.id}`);
      expect(screen.getByRole("button", { name: /Teach this Concept/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Teach this Concept/i }));

    await waitFor(() => {
      expect(createSessionSpy).toHaveBeenCalledWith("mock-token", MOCK_ARTICLE.id, {
        resumeActive: true,
      });
      expect(router.state.location.pathname).toBe("/studio/22222222-2222-2222-2222-222222222222");
      expect(screen.getByText("Hi! Explain Raft to me in plain words.")).toBeInTheDocument();
    });

    getSourceDetailSpy.mockRestore();
    createSessionSpy.mockRestore();
    getSessionSpy.mockRestore();
  });
});
