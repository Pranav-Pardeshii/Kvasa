import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { apiRequest, getApiBaseUrl } from "./client";

describe("client API utility", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  describe("getApiBaseUrl", () => {
    it("returns default /api/v1 when env var is not set", () => {
      expect(getApiBaseUrl()).toBe("/api/v1");
    });
  });

  describe("apiRequest", () => {
    it("injects Authorization bearer token and JSON content-type", async () => {
      const mockFetch = vi.fn().mockResolvedValue({
        status: 200,
        ok: true,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ message: "success" }),
      });
      global.fetch = mockFetch;

      const result = await apiRequest<{ message: string }>("test-token-123", "/sources", {
        method: "POST",
        body: JSON.stringify({ title: "Test Article" }),
      });

      expect(result).toEqual({ message: "success" });
      expect(mockFetch).toHaveBeenCalledTimes(1);

      const [url, init] = mockFetch.mock.calls[0];
      expect(url).toBe("/api/v1/sources");
      const headers = new Headers(init.headers);
      expect(headers.get("Authorization")).toBe("Bearer test-token-123");
      expect(headers.get("Content-Type")).toBe("application/json");
    });

    it("does not set Content-Type for FormData body", async () => {
      const mockFetch = vi.fn().mockResolvedValue({
        status: 200,
        ok: true,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ id: "uploaded" }),
      });
      global.fetch = mockFetch;

      const formData = new FormData();
      formData.append("audio", new Blob(["mock-audio"]), "audio.webm");

      const result = await apiRequest<{ id: string }>("test-token", "/sessions/123/voice-turns", {
        method: "POST",
        body: formData,
      });

      expect(result).toEqual({ id: "uploaded" });
      const [, init] = mockFetch.mock.calls[0];
      const headers = new Headers(init.headers);
      expect(headers.get("Authorization")).toBe("Bearer test-token");
      expect(headers.has("Content-Type")).toBe(false);
    });

    it("handles 204 No Content response gracefully", async () => {
      const mockFetch = vi.fn().mockResolvedValue({
        status: 204,
        ok: true,
        headers: new Headers(),
      });
      global.fetch = mockFetch;

      const result = await apiRequest<void>("token", "/sources/123", {
        method: "DELETE",
      });

      expect(result).toBeUndefined();
    });

    it("extracts RFC 9457 Problem Details error detail", async () => {
      const mockFetch = vi.fn().mockResolvedValue({
        status: 409,
        ok: false,
        headers: new Headers({ "content-type": "application/problem+json" }),
        json: async () => ({
          title: "Conflict",
          status: 409,
          detail: "Session evaluation is already in progress.",
          code: "resource_conflict",
        }),
      });
      global.fetch = mockFetch;

      await expect(
        apiRequest("token", "/sessions/123/evaluate", { method: "POST" }),
      ).rejects.toThrow("Session evaluation is already in progress.");
    });

    it("falls back to Problem Details title if detail is missing", async () => {
      const mockFetch = vi.fn().mockResolvedValue({
        status: 400,
        ok: false,
        headers: new Headers({ "content-type": "application/problem+json" }),
        json: async () => ({
          title: "Bad Request",
          status: 400,
          code: "bad_request",
        }),
      });
      global.fetch = mockFetch;

      await expect(apiRequest("token", "/sessions/123/turns", { method: "POST" })).rejects.toThrow(
        "Bad Request",
      );
    });

    it("handles non-JSON error response fallback", async () => {
      const mockFetch = vi.fn().mockResolvedValue({
        status: 503,
        ok: false,
        headers: new Headers({ "content-type": "text/plain" }),
        text: async () => "Service Unavailable",
      });
      global.fetch = mockFetch;

      await expect(
        apiRequest("token", "/sessions/123/evaluate", { method: "POST" }),
      ).rejects.toThrow("Service Unavailable");
    });
  });
});
