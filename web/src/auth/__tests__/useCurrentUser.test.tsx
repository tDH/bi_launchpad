import { describe, it, expect, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useCurrentUser } from "../useCurrentUser";

function wrapper(qc: QueryClient) {
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={qc}>{children}</QueryClientProvider>
  );
}

describe("useCurrentUser", () => {
  it("returns the user when /api/me succeeds", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ email: "me@x", display_name: "Me" }),
    }) as unknown as typeof fetch;

    const qc = new QueryClient();
    const { result } = renderHook(() => useCurrentUser(), { wrapper: wrapper(qc) });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data).toEqual({ email: "me@x", display_name: "Me" });
  });

  it("returns redirectToLogin=true when 401", async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 401 }) as unknown as typeof fetch;

    const qc = new QueryClient();
    const { result } = renderHook(() => useCurrentUser(), { wrapper: wrapper(qc) });

    await waitFor(() => expect(result.current.redirectToLogin).toBe(true));
  });
});
