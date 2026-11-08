const apiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim() || "/api/v1";

export type Project = {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
};

export type ProjectInput = {
  name: string;
  description: string | null;
};

export type ProjectList = {
  items: Project[];
  pagination: {
    limit: number;
    offset: number;
    has_more: boolean;
  };
};

async function request<T>(token: string, path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  headers.set("Authorization", "Bearer " + token);
  if (init.body) headers.set("Content-Type", "application/json");

  const response = await fetch(apiBaseUrl + path, { ...init, headers });
  if (response.status === 204) return undefined as T;

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
        ? payload.detail
        : typeof payload === "object" &&
            payload !== null &&
            "title" in payload &&
            typeof payload.title === "string"
          ? payload.title
          : "The request failed.";
    throw new Error(detail);
  }

  return payload as T;
}

export function listProjects(token: string, offset: number): Promise<ProjectList> {
  const query = new URLSearchParams({ limit: "20", offset: String(offset) });
  return request<ProjectList>(token, "/projects?" + query.toString());
}

export function createProject(token: string, input: ProjectInput): Promise<Project> {
  return request<Project>(token, "/projects", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateProject(
  token: string,
  projectId: string,
  input: ProjectInput,
): Promise<Project> {
  return request<Project>(token, "/projects/" + projectId, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export function deleteProject(token: string, projectId: string): Promise<void> {
  return request<void>(token, "/projects/" + projectId, { method: "DELETE" });
}
