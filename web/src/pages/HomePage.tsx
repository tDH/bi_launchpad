import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";

interface CatalogReport {
  report_id: string;
  report_name: string;
  workspace_id: string;
  workspace_name: string;
}

interface TopReport {
  report_id: string;
  launches: number;
}

export default function HomePage() {
  const [q, setQ] = useState("");

  const catalogQuery = useQuery({
    queryKey: ["catalog"],
    queryFn: () => apiFetch<{ reports: CatalogReport[] }>("/api/catalog"),
  });

  const topQuery = useQuery({
    queryKey: ["top10"],
    queryFn: () => apiFetch<{ reports: TopReport[] }>("/api/me/top10"),
  });

  useEffect(() => {
    fetch("/api/log/home-view", {
      method: "POST",
      credentials: "include",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ source_page: "home" }),
    }).catch(() => undefined); // best-effort
  }, []);

  const filtered = useMemo(() => {
    const all = catalogQuery.data?.reports ?? [];
    const needle = q.trim().toLowerCase();
    if (!needle) return all;
    return all.filter(
      (r) =>
        r.report_name.toLowerCase().includes(needle) ||
        r.workspace_name.toLowerCase().includes(needle),
    );
  }, [q, catalogQuery.data]);

  const topReports = topQuery.data?.reports ?? [];
  const reportsById = useMemo(() => {
    const m = new Map<string, CatalogReport>();
    for (const r of catalogQuery.data?.reports ?? []) m.set(r.report_id, r);
    return m;
  }, [catalogQuery.data]);

  return (
    <div className="space-y-6">
      <section className="text-center">
        <h1 className="text-2xl font-semibold">Find a report</h1>
        <p className="text-sm text-gray-600">
          Type to filter the catalog by report or app name.
        </p>
      </section>

      <input
        type="search"
        placeholder="🔍 Search reports or apps…"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        className="w-full rounded-md border border-gray-300 bg-white px-4 py-3 text-base shadow-sm"
      />

      {topReports.length > 0 && (
        <section>
          <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
            Your top 10 · last 14 days
          </div>
          <div className="flex gap-2 overflow-x-auto pb-1">
            {topReports.map((t, i) => {
              const r = reportsById.get(t.report_id);
              if (!r) return null;
              return (
                <Link
                  key={t.report_id}
                  to={`/domain/${r.workspace_id}?from=${r.report_id}`}
                  className="flex-shrink-0 rounded-full border border-gray-300 bg-white px-3 py-1.5
                             text-xs hover:border-gray-400"
                >
                  {i + 1}. {r.report_name}
                </Link>
              );
            })}
          </div>
        </section>
      )}

      <section>
        <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
          Report catalog · {filtered.length} reports
        </div>
        <ul className="flex flex-col gap-1.5">
          {filtered.map((r) => (
            <li key={r.report_id}>
              <Link
                to={`/domain/${r.workspace_id}?from=${r.report_id}`}
                className="flex items-center justify-between rounded-md border border-gray-200
                           bg-white px-4 py-3 hover:border-gray-300"
              >
                <span>
                  <strong className="font-medium">{r.report_name}</strong>{" "}
                  <span className="text-sm text-gray-500">{r.workspace_name}</span>
                </span>
                <span className="text-gray-400">→</span>
              </Link>
            </li>
          ))}
          {filtered.length === 0 && (
            <li className="py-6 text-center text-sm text-gray-500">
              No reports match — try fewer words.
            </li>
          )}
        </ul>
      </section>
    </div>
  );
}
