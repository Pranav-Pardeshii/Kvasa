export interface ApiProblemDetails {
  title?: string;
  detail?: string;
  code?: string;
  status?: number;
  instance?: string;
  request_id?: string;
}

export function getApiBaseUrl(): string {
  const envUrl = import.meta.env.VITE_API_BASE_URL?.trim();
  const url = envUrl || "/api/v1";
  return url.replace(/\/+$/, "");
}

export async function apiRequest<T>(token: string, path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = `${getApiBaseUrl()}${normalizedPath}`;

  const response = await fetch(url, {
    ...init,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  const isJson =
    contentType.includes("application/json") || contentType.includes("application/problem+json");
  const payload = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    const errorPayload =
      typeof payload === "object" && payload !== null ? (payload as ApiProblemDetails) : null;
    const message =
      errorPayload?.detail ??
      errorPayload?.title ??
      (typeof payload === "string" && payload.trim()
        ? payload
        : `Request failed with status ${response.status}`);
    throw new Error(message);
  }

  return payload as T;
}
