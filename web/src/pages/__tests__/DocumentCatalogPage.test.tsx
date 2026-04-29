import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import DocumentCatalogPage from "../DocumentCatalogPage";

const DOCS = [
  {
    doc_id: "d1",
    report_id: "r1",
    report_name: "Sales Dashboard",
    workspace_id: "w1",
    workspace_name: "Finance",
    document_name: "Sales User Guide.docx",
    sharepoint_url: "https://example.sharepoint.com/sales/guide.docx",
    doc_type: "docx",
    modified_at: new Date(Date.now() - 2 * 86_400_000).toISOString(),
  },
  {
    doc_id: "d2",
    report_id: "r2",
    report_name: "Inventory Report",
    workspace_id: "w1",
    workspace_name: "Finance",
    document_name: "Inventory FAQ.pdf",
    sharepoint_url: "https://example.sharepoint.com/inv/faq.pdf",
    doc_type: "pdf",
    modified_at: new Date(Date.now() - 3 * 3_600_000).toISOString(),
  },
];

function renderAt(path: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <DocumentCatalogPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("DocumentCatalogPage", () => {
  beforeEach(() => {
    global.fetch = vi.fn((url) => {
      const u = String(url);
      if (u === "/api/documents") {
        return Promise.resolve({ ok: true, json: async () => ({ documents: DOCS }) });
      }
      if (u.startsWith("/api/documents?report_id=")) {
        const id = decodeURIComponent(u.split("=")[1]);
        return Promise.resolve({
          ok: true,
          json: async () => ({ documents: DOCS.filter((d) => d.report_id === id) }),
        });
      }
      if (u === "/api/catalog") {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            reports: [
              { report_id: "r1", report_name: "Sales Dashboard", workspace_id: "w1", workspace_name: "Finance" },
              { report_id: "r2", report_name: "Inventory Report", workspace_id: "w1", workspace_name: "Finance" },
              { report_id: "r-empty", report_name: "Empty Report", workspace_id: "w1", workspace_name: "Finance" },
            ],
          }),
        });
      }
      return Promise.reject(new Error(`unexpected fetch: ${u}`));
    }) as unknown as typeof fetch;
  });

  it("renders all document rows", async () => {
    renderAt("/docs");
    expect(await screen.findByText("Sales User Guide.docx")).toBeInTheDocument();
    expect(screen.getByText("Inventory FAQ.pdf")).toBeInTheDocument();
  });

  it("filters by search input", async () => {
    renderAt("/docs");
    await screen.findByText("Sales User Guide.docx");
    fireEvent.change(screen.getByPlaceholderText(/search/i), {
      target: { value: "inventory" },
    });
    expect(screen.queryByText("Sales User Guide.docx")).not.toBeInTheDocument();
    expect(screen.getByText("Inventory FAQ.pdf")).toBeInTheDocument();
  });

  it("pre-filters when ?report=<id> is in the URL and shows the active chip", async () => {
    renderAt("/docs?report=r2");
    expect(await screen.findByText("Inventory FAQ.pdf")).toBeInTheDocument();
    expect(screen.queryByText("Sales User Guide.docx")).not.toBeInTheDocument();
    // Active filter chip resolves the report name from the first row
    expect(screen.getByText(/showing docs for/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/clear filter/i)).toBeInTheDocument();
  });

  it("shows the empty-state for a report with no documents", async () => {
    renderAt("/docs?report=r-empty");
    expect(
      await screen.findByText(/no documents for this report yet/i),
    ).toBeInTheDocument();
    // Falls back to /api/catalog to resolve the report_name
    expect(await screen.findByText(/empty report/i)).toBeInTheDocument();
  });

  it("opens documents in a new tab via target=_blank", async () => {
    renderAt("/docs");
    const link = await screen.findByText("Sales User Guide.docx");
    const anchor = link.closest("a");
    expect(anchor).toHaveAttribute("target", "_blank");
    expect(anchor).toHaveAttribute("href", DOCS[0].sharepoint_url);
  });
});
