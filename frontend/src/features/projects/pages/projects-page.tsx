import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AuthPanel } from "../../auth/auth-panel";
import { useAuth } from "../../auth/auth-provider";
import {
  createProject,
  deleteProject,
  listProjects,
  updateProject,
  type Project,
} from "../api/projects-api";
import { ProjectForm } from "../components/project-form";

const PAGE_SIZE = 20;

export function ProjectsPage() {
  const { configured, loading, session, signOut } = useAuth();
  const queryClient = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [editingProjectId, setEditingProjectId] = useState<string | null>(null);
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);
  const [signOutError, setSignOutError] = useState<string | null>(null);
  const token = session?.access_token ?? "";
  const userId = session?.user.id ?? "";

  const projectsQuery = useQuery({
    queryKey: ["projects", userId, offset],
    queryFn: () => listProjects(token, offset),
    enabled: Boolean(token),
  });

  const refreshProjects = async () => {
    await queryClient.invalidateQueries({ queryKey: ["projects", userId] });
  };

  const createMutation = useMutation({
    mutationFn: (input: { name: string; description: string | null }) =>
      createProject(token, input),
    onSuccess: async () => {
      setOffset(0);
      await refreshProjects();
    },
  });

  const updateMutation = useMutation({
    mutationFn: (variables: {
      project: Project;
      input: { name: string; description: string | null };
    }) => updateProject(token, variables.project.id, variables.input),
    onSuccess: async () => {
      setEditingProjectId(null);
      await refreshProjects();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (projectId: string) => deleteProject(token, projectId),
    onSuccess: async () => {
      setPendingDeleteId(null);
      const remainingOnPage = (projectsQuery.data?.items.length ?? 0) - 1;
      if (remainingOnPage <= 0 && offset > 0) {
        setOffset((prev) => Math.max(0, prev - PAGE_SIZE));
      }
      await refreshProjects();
    },
  });

  if (!configured) {
    return (
      <main className="page-shell">
        <section className="hero setup-panel" aria-labelledby="setup-title">
          <p className="eyebrow">One-time setup</p>
          <h1 id="setup-title">Connect Supabase Auth.</h1>
          <p className="description">
            Add VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY to the repository-root .env
            file. The publishable key is intended for browser use; never put a secret key here.
          </p>
        </section>
      </main>
    );
  }

  if (loading) {
    return (
      <main className="page-shell">
        <p role="status">Loading your session…</p>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="page-shell">
        <AuthPanel />
      </main>
    );
  }

  const requestError =
    deleteMutation.error?.message ?? projectsQuery.error?.message ?? signOutError ?? null;

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <a className="wordmark" href="/">
          Project Starter
        </a>
        <div className="account-actions">
          <span className="account-email">{session.user.email ?? session.user.id}</span>
          <button
            className="button button-secondary"
            type="button"
            onClick={async () => {
              setSignOutError(null);
              try {
                await signOut();
                queryClient.removeQueries({ queryKey: ["projects"] });
              } catch (cause) {
                setSignOutError(cause instanceof Error ? cause.message : "Could not sign out.");
              }
            }}
          >
            Sign out
          </button>
        </div>
      </header>

      <section className="workspace-content" aria-labelledby="page-title">
        <div className="workspace-intro">
          <div>
            <p className="eyebrow">Your workspace</p>
            <h1 id="page-title">Projects</h1>
            <p className="description">Create and manage projects owned by your account.</p>
          </div>
          <span className="count-label">{projectsQuery.data?.items.length ?? 0} on this page</span>
        </div>

        <section className="create-panel" aria-labelledby="create-title">
          <h2 id="create-title">New project</h2>
          <ProjectForm
            submitLabel="Create project"
            resetOnSubmit
            busy={createMutation.isPending}
            error={createMutation.error?.message}
            onSubmit={async (input) => createMutation.mutateAsync(input).then(() => undefined)}
          />
        </section>

        {requestError && (
          <p className="form-error page-error" role="alert">
            {requestError}
          </p>
        )}

        <section className="projects-section" aria-labelledby="projects-title">
          <div className="section-heading">
            <h2 id="projects-title">Your projects</h2>
            {projectsQuery.isFetching && <span className="muted-label">Refreshing…</span>}
          </div>

          {projectsQuery.isPending && <p className="empty-state">Loading projects…</p>}
          {!projectsQuery.isPending && projectsQuery.data?.items.length === 0 && (
            <p className="empty-state">No projects yet. Create your first one above.</p>
          )}

          <div className="project-grid">
            {projectsQuery.data?.items.map((project: Project) => (
              <article className="project-card" key={project.id}>
                {editingProjectId === project.id ? (
                  <>
                    <h3>Edit project</h3>
                    <ProjectForm
                      key={project.id}
                      initialValue={{
                        name: project.name,
                        description: project.description,
                      }}
                      submitLabel="Save changes"
                      busy={updateMutation.isPending}
                      error={updateMutation.error?.message}
                      onCancel={() => setEditingProjectId(null)}
                      onSubmit={async (input) =>
                        updateMutation.mutateAsync({ project, input }).then(() => undefined)
                      }
                    />
                  </>
                ) : (
                  <>
                    <div className="project-card-heading">
                      <div>
                        <h3>{project.name}</h3>
                        <p>{project.description || "No description provided."}</p>
                      </div>
                      <span className="project-mark" aria-hidden="true">
                        {project.name.slice(0, 1).toUpperCase()}
                      </span>
                    </div>
                    <p className="project-meta">
                      Updated {new Date(project.updated_at).toLocaleDateString()}
                    </p>
                    <div className="form-actions">
                      <button
                        className="button button-secondary"
                        type="button"
                        onClick={() => {
                          setEditingProjectId(project.id);
                          setPendingDeleteId(null);
                          updateMutation.reset();
                        }}
                      >
                        Edit
                      </button>
                      <button
                        className="button button-danger"
                        type="button"
                        onClick={() => setPendingDeleteId(project.id)}
                      >
                        Delete
                      </button>
                    </div>
                    {pendingDeleteId === project.id && (
                      <div
                        className="delete-confirmation"
                        role="group"
                        aria-label={"Delete " + project.name}
                      >
                        <p>Delete this project permanently?</p>
                        <div className="form-actions">
                          <button
                            className="button button-secondary"
                            type="button"
                            onClick={() => setPendingDeleteId(null)}
                          >
                            Cancel
                          </button>
                          <button
                            className="button button-danger"
                            type="button"
                            disabled={deleteMutation.isPending}
                            onClick={() => deleteMutation.mutate(project.id)}
                          >
                            Confirm delete
                          </button>
                        </div>
                      </div>
                    )}
                  </>
                )}
              </article>
            ))}
          </div>

          {projectsQuery.data && (
            <nav className="pagination" aria-label="Project pages">
              <button
                className="button button-secondary"
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                Previous
              </button>
              <span>Page {Math.floor(offset / PAGE_SIZE) + 1}</span>
              <button
                className="button button-secondary"
                type="button"
                disabled={!projectsQuery.data.pagination.has_more}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Next
              </button>
            </nav>
          )}
        </section>
      </section>
    </main>
  );
}
