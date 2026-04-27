import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import HomePage from "../HomePage";

function renderWithQuery() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("HomePage", () => {
  beforeEach(() => {
    global.fetch = vi.fn((url) => {
      if (String(url).endsWith("/api/catalog")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            reports: [
              { report_id: "r1", report_name: "Sales Pipeline", workspace_id: "w1",
                workspace_name: "Sales" },
              { report_id: "r2", report_name: "Inventory Daily", workspace_id: "w2",
                workspace_name: "Supply Chain" },
            ],
          }),
        });
      }
      if (String(url).endsWith("/api/me/top10")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({ reports: [{ report_id: "r1", launches: 5 }] }),
        });
      }
      if (String(url).endsWith("/api/log/home-view")) {
        return Promise.resolve({ ok: true, status: 204, json: async () => ({}) });
      }
      return Promise.reject(new Error("unexpected fetch"));
    }) as unknown as typeof fetch;
  });

  it("renders catalog rows", async () => {
    renderWithQuery();
    expect(await screen.findByText("Sales Pipeline")).toBeInTheDocument();
    expect(screen.getByText("Inventory Daily")).toBeInTheDocument();
  });

  it("filters catalog by search input (substring on name + workspace)", async () => {
    renderWithQuery();
    await screen.findByText("Sales Pipeline");
    fireEvent.change(screen.getByPlaceholderText(/search/i), {
      target: { value: "supply" },
    });
    expect(screen.queryByText("Sales Pipeline")).not.toBeInTheDocument();
    expect(screen.getByText("Inventory Daily")).toBeInTheDocument();
  });

  it("logs a home_view event on mount", async () => {
    renderWithQuery();
    await waitFor(() =>
      expect(global.fetch).toHaveBeenCalledWith(
        "/api/log/home-view",
        expect.objectContaining({ method: "POST" }),
      ),
    );
  });
});
