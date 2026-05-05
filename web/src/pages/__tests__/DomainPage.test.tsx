import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import DomainPage from "../DomainPage";

const MOCK_DOMAIN = {
  workspace_id: "W1",
  workspace_name: "Sales",
  summary: "Sales domain summary",
  banner_image_url: null,
  docs_url: "https://docs/sales",
  app_url: "https://app/sales",
  reports: [
    {
      report_id: "R1",
      report_name: "Pipeline Report",
      report_url: "https://app/sales/pipeline",
      last_refresh_at: "2026-04-26T06:00:00Z",
      last_refresh_status: "Completed",
      summary: "Pipeline summary",
      documentation_url: "https://docs/pipeline",
      lineage: [{ name: "CMR", icon_url: null }, { name: "ERP", icon_url: null }],
      videos: [
        { id: 1, title: "Intro", embed_url: "https://video/intro" },
        { id: 2, title: "Deep Dive", embed_url: "https://video/deep" },
        { id: 3, title: "V3", embed_url: "https://video/v3" },
        { id: 4, title: "V4", embed_url: "https://video/v4" },
        { id: 5, title: "V5", embed_url: "https://video/v5" },
        { id: 6, title: "Extra Video", embed_url: "https://video/extra" },
      ],
    },
    {
      report_id: "R2",
      report_name: "Forecast Report",
      report_url: "https://app/sales/forecast",
      last_refresh_at: null,
      last_refresh_status: "Unknown",
      summary: null,
      documentation_url: null,
      lineage: [],
      videos: [],
    },
  ],
};

function renderPage(from?: string) {
  const url = from ? `/domain/W1?from=${from}` : "/domain/W1";
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[url]}>
        <Routes>
          <Route path="/domain/:workspaceId" element={<DomainPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("DomainPage", () => {
  beforeEach(() => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => MOCK_DOMAIN,
    }) as unknown as typeof fetch;
  });

  it("renders workspace name and summary", async () => {
    renderPage();
    expect(await screen.findByText("Sales")).toBeInTheDocument();
    expect(screen.getByText("Sales domain summary")).toBeInTheDocument();
  });

  it("renders Launch App link pointing at app_url", async () => {
    renderPage();
    await screen.findByText("Sales");
    const launch = screen.getByRole("link", { name: /launch app/i });
    expect(launch).toHaveAttribute("href", "https://app/sales");
  });

  it("report row name links to /api/launch/{report_id}", async () => {
    renderPage();
    await screen.findByText("Pipeline Report");
    const link = screen.getByRole("link", { name: "Pipeline Report" });
    expect(link).toHaveAttribute("href", "/api/launch/R1?source=catalog");
  });

  it("renders lineage chips for first report", async () => {
    renderPage();
    await screen.findByText("CMR");
    expect(screen.getByText("ERP")).toBeInTheDocument();
  });

  it("does not render the training-videos block", async () => {
    renderPage();
    await screen.findByText("Pipeline Report");
    expect(screen.queryByText(/training videos/i)).not.toBeInTheDocument();
    expect(screen.queryByText("▶ Intro")).not.toBeInTheDocument();
  });

  it("highlighted row has data-highlighted=true when ?from matches", async () => {
    renderPage("R1");
    await screen.findByText("Pipeline Report");
    const rows = document.querySelectorAll("li[data-highlighted='true']");
    expect(rows.length).toBe(1);
  });

  it("non-highlighted row has data-highlighted=false", async () => {
    renderPage("R1");
    await screen.findByText("Forecast Report");
    const rows = document.querySelectorAll("li[data-highlighted='false']");
    expect(rows.length).toBe(1);
  });
});
