import { useEffect, useRef } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";
import CertBadge from "../components/CertBadge";
import DocumentIcon from "../components/DocumentIcon";

interface Lineage { name: string; icon_url: string | null }
interface Video { id: number; title: string; embed_url: string }
interface Report {
  report_id: string;
  report_name: string;
  report_url: string;
  last_refresh_at: string | null;
  last_refresh_status: string;
  summary: string | null;
  documentation_url: string | null;
  certification_status: string | null;
  lineage: Lineage[];
  videos: Video[];
}
interface DomainPayload {
  workspace_id: string;
  workspace_name: string;
  summary: string | null;
  banner_image_url: string | null;
  docs_url: string | null;
  app_url: string;
  reports: Report[];
}

export default function DomainPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const [searchParams] = useSearchParams();
  const fromReportId = searchParams.get("from");

  const { data, isLoading, error } = useQuery({
    queryKey: ["domain", workspaceId],
    queryFn: () => apiFetch<DomainPayload>(`/api/domain/${workspaceId}`),
    enabled: Boolean(workspaceId),
  });

  const highlightedRowRef = useRef<HTMLLIElement | null>(null);

  useEffect(() => {
    if (highlightedRowRef.current?.scrollIntoView) {
      highlightedRowRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [data]);

  if (isLoading) return <div className="text-sm text-gray-500">Loading…</div>;
  if (error || !data) return <div className="text-sm text-red-600">Failed to load.</div>;

  return (
    <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
      <div
        className="flex flex-col justify-end px-8 py-10 text-white"
        style={{
          minHeight: 220,
          background: "url(/img/gen1.jpg) center/cover no-repeat",
        }}
      >
        <div className="text-xs uppercase tracking-widest opacity-90 drop-shadow">Power BI App</div>
        <h1 className="text-2xl font-semibold drop-shadow">{data.workspace_name}</h1>
        {data.summary && <p className="mt-1 text-sm opacity-95 drop-shadow">{data.summary}</p>}
      </div>

      <div className="flex items-center justify-between border-b border-gray-200 bg-gray-50 px-7 py-4">
        <div className="text-xs text-gray-600">
          {data.reports.length} reports
        </div>
        <a
          href={data.app_url}
          className="rounded-md bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          ▶ Launch App
        </a>
      </div>

      <ul>
        {data.reports.map((r) => {
          const highlighted = r.report_id === fromReportId;
          return (
            <li
              key={r.report_id}
              data-highlighted={highlighted}
              ref={highlighted ? highlightedRowRef : undefined}
              className={
                "border-b border-gray-100 px-7 py-5 transition-colors duration-[2000ms] " +
                (highlighted ? "bg-yellow-100" : "bg-white")
              }
            >
              <div className="flex flex-wrap items-center gap-3">
                <a
                  href={`/api/launch/${r.report_id}?source=catalog`}
                  className="text-base font-semibold text-blue-700 hover:underline"
                >
                  {r.report_name}
                </a>
                <span className="h-4 w-px flex-shrink-0 bg-gray-300" aria-hidden="true" />
                <CertBadge status={r.certification_status} variant="light" />
                {r.lineage.length > 0 && (
                  <>
                    <span className="h-4 w-px flex-shrink-0 bg-gray-300" aria-hidden="true" />
                    <div className="flex flex-wrap items-center gap-1">
                      {r.lineage.map((l) => (
                        <span
                          key={l.name}
                          className="rounded bg-gray-200 px-2 py-0.5 text-[11px] text-gray-700"
                        >
                          {l.name}
                        </span>
                      ))}
                    </div>
                  </>
                )}
                <div className="ml-auto flex items-center gap-4">
                  <DocumentIcon reportId={r.report_id} />
                  <RefreshStatus status={r.last_refresh_status} at={r.last_refresh_at} />
                </div>
              </div>
              {r.summary && (
                <div className="mt-1 text-sm text-gray-600">{r.summary}</div>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function RefreshStatus({ status, at }: { status: string; at: string | null }) {
  const ok = status === "Completed";
  return (
    <span className={`text-xs ${ok ? "text-green-700" : "text-red-700"}`}>
      ● {ok ? "Report Refreshed" : "FAILED"}
      {at && ` · ${new Date(at).toLocaleString()}`}
    </span>
  );
}
