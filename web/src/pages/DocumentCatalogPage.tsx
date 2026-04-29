import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";
import DocumentRow from "../components/DocumentRow";

interface DocumentItem {
  doc_id: string;
  report_id: string;
  report_name: string;
  workspace_id: string;
  workspace_name: string;
  document_name: string;
  sharepoint_url: string;
  doc_type: string;
  modified_at: string;
}

interface CatalogReport {
  report_id: string;
  report_name: string;
}

export default function DocumentCatalogPage() {
  const [searchParams] = useSearchParams();
  const reportFilter = searchParams.get("report");
  const [q, setQ] = useState("");

  const docsQuery = useQuery({
    queryKey: ["documents", { reportId: reportFilter ?? null }],
    queryFn: () => {
      const path = reportFilter
        ? `/api/documents?report_id=${encodeURIComponent(reportFilter)}`
        : "/api/documents";
      return apiFetch<{ documents: DocumentItem[] }>(path);
    },
  });

  const documents = docsQuery.data?.documents ?? [];

  // When the filtered query is empty, fall back to /api/catalog so we can
  // still resolve the report_name for the active filter chip.
  const fallbackCatalog = useQuery({
    queryKey: ["catalog"],
    queryFn: () => apiFetch<{ reports: CatalogReport[] }>("/api/catalog"),
    enabled: Boolean(reportFilter) && documents.length === 0 && !docsQuery.isLoading,
  });

  const activeReportName = useMemo(() => {
    if (!reportFilter) return null;
    if (documents.length > 0) return documents[0].report_name;
    return (
      fallbackCatalog.data?.reports.find((r) => r.report_id === reportFilter)
        ?.report_name ?? null
    );
  }, [reportFilter, documents, fallbackCatalog.data]);

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    if (!needle) return documents;
    return documents.filter(
      (d) =>
        d.document_name.toLowerCase().includes(needle) ||
        d.report_name.toLowerCase().includes(needle) ||
        d.workspace_name.toLowerCase().includes(needle),
    );
  }, [q, documents]);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-extrabold tracking-tight text-white">Document Catalog</h1>
        <p className="mt-1 text-sm text-slate-400">
          Search supporting documents across all reports.
        </p>
      </header>

      {reportFilter && (
        <div className="flex items-center gap-2 text-sm">
          <span className="text-slate-400">Showing docs for:</span>
          <span
            className="inline-flex items-center gap-2 rounded-full bg-orange-900/30
                       px-3 py-1 text-xs font-medium text-orange-300"
          >
            {activeReportName ?? "selected report"}
            <Link
              to="/docs"
              aria-label="Clear filter"
              className="text-orange-300/70 hover:text-orange-100"
            >
              ✕
            </Link>
          </span>
        </div>
      )}

      <input
        type="search"
        placeholder="Search documents, reports, or apps…"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        className="w-full rounded-lg border border-slate-700 bg-slate-800 px-4 py-3
                   text-white placeholder:text-slate-500
                   focus:border-orange-500 focus:outline-none"
      />

      <section>
        <div className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-400">
          Documents · {filtered.length}
        </div>
        <ul className="flex flex-col gap-2">
          {filtered.map((d) => (
            <li key={d.doc_id}>
              <DocumentRow
                documentName={d.document_name}
                sharepointUrl={d.sharepoint_url}
                docType={d.doc_type}
                workspaceName={d.workspace_name}
                reportName={d.report_name}
                modifiedAt={d.modified_at}
              />
            </li>
          ))}
          {filtered.length === 0 && (
            <li className="py-6 text-center text-sm text-slate-400">
              {emptyMessage(reportFilter, q, docsQuery.isLoading)}
            </li>
          )}
        </ul>
      </section>
    </div>
  );
}

function emptyMessage(reportFilter: string | null, q: string, loading: boolean): string {
  if (loading) return "Loading…";
  if (q.trim()) return "No documents match — try fewer words.";
  if (reportFilter) return "No documents for this report yet.";
  return "No documents in the catalog yet.";
}
