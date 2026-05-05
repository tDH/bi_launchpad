import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";
import MarqueeBanner from "../components/MarqueeBanner";
import { FEATURES } from "../features";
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

interface MdpStatus {
  is_operational: boolean;
  session_name: string;
  session_status: string; // "Successful" | "Warning"
  built_at: string;
}

function MdpStatusPanel() {
  const { data, isLoading } = useQuery({
    queryKey: ["mdp-status"],
    queryFn: () => apiFetch<MdpStatus | null>("/api/mdp/status"),
  });

  if (isLoading) return null;

  if (!data) {
    return (
      <div className="rounded-lg border border-slate-700/60 bg-slate-900/90 px-4 py-3 text-xs text-slate-400 backdrop-blur-sm">
        No status data
      </div>
    );
  }

  const dotColor = !data.is_operational
    ? "bg-red-400"
    : data.session_status === "Warning"
    ? "bg-amber-400"
    : "bg-green-400";

  const sessionDotColor =
    data.session_status === "Warning" ? "bg-amber-400" : "bg-green-400";

  const formattedDate = new Date(data.built_at).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  const liveLabel = data.is_operational ? "Live" : "Offline";
  const liveLabelColor = data.is_operational ? "text-green-400" : "text-red-400";

  return (
    <div className="min-w-[210px] rounded-lg border border-slate-700/60 bg-slate-900/90 px-4 py-3 backdrop-blur-sm">
      {/* Header */}
      <div className="flex items-center gap-2">
        <span className="text-sm font-semibold text-white">MDP Status</span>
        <span className={`ml-1 text-sm font-semibold ${liveLabelColor}`}>{liveLabel}</span>
      </div>

      <hr className="my-2.5 border-slate-700/60" />

      {/* Refresh data */}
      <div className="space-y-1 text-xs">
        <div>
          <span className="text-slate-400">Refresh Session </span>
          <span className="font-medium text-slate-100">{data.session_name}</span>
        </div>
        <div>
          <span className="text-slate-400">Completed </span>
          <span className="text-slate-200">{formattedDate}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="text-slate-400">Status </span>
          <span className={`h-1.5 w-1.5 flex-shrink-0 rounded-full ${sessionDotColor}`} />
          <span className="text-slate-200">{data.session_status}</span>
        </div>
      </div>
    </div>
  );
}

type Section = { path: string; icon: string; title: string; desc: string };

const SECTIONS: Section[] = [
  ...(FEATURES.blog       ? [{ path: "/blog",  icon: "📰", title: "Blog",        desc: "Latest updates and articles" }] : []),
  ...(FEATURES.mdpLineage ? [{ path: "/about", icon: "🔗", title: "MDP Lineage", desc: "Data lineage and source mapping" }] : []),
  { path: "/docs",   icon: "📚", title: "Document Catalog", desc: "Guides and reference material" },
  { path: "/repair", icon: "🔧", title: "Repair",           desc: "Reports in for a refurb" },
];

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
      <MarqueeBanner />

      {/* Hero band */}
      <section className="rounded-xl bg-gradient-to-r from-orange-600 to-orange-400 px-8 py-10">
        <div className="mb-6 flex items-start justify-between gap-4">
          <div>
            <div className="text-2xl font-extrabold tracking-tight text-white">Aggreko</div>
            <div className="mt-0.5 text-sm font-medium text-orange-100">ABI Report Launchpad</div>
          </div>
          <MdpStatusPanel />
        </div>
        <input
          type="search"
          placeholder="Search reports or apps…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="mt-4 w-full rounded-lg border border-white/30 bg-white/20 px-4 py-3
                     text-white placeholder:text-orange-100 backdrop-blur-sm
                     focus:bg-white focus:text-gray-900 focus:placeholder:text-gray-400
                     focus:outline-none transition-colors"
        />
      </section>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[260px_1fr]">

        {/* LEFT SIDEBAR */}
        <aside className="space-y-4">
          {/* Welcome video placeholder */}
          <div className="overflow-hidden rounded-xl border border-slate-700 bg-slate-800">
            {/* Replace the div below with an <iframe> when a real embed URL is available */}
            <div className="relative flex aspect-video items-center justify-center bg-slate-950">
              <div className="flex flex-col items-center gap-2 text-white/50">
                <span className="text-4xl">▶</span>
                <span className="text-xs tracking-wide uppercase">Getting started</span>
              </div>
            </div>
            <div className="p-3">
              <p className="text-sm font-semibold text-gray-100">Welcome to ABI Launchpad</p>
              <p className="text-xs text-slate-400">A quick intro to finding and using reports</p>
            </div>
          </div>

          {/* Section cards */}
          <nav className="space-y-2">
            {SECTIONS.map((s) => (
              <Link
                key={s.path}
                to={s.path}
                className="flex items-center gap-3 rounded-lg border border-slate-700 bg-slate-800 p-3
                           transition hover:border-orange-500 hover:bg-slate-750"
              >
                <span className="text-lg leading-none">{s.icon}</span>
                <div>
                  <div className="text-sm font-medium text-gray-100">{s.title}</div>
                  <div className="text-xs text-slate-400">{s.desc}</div>
                </div>
              </Link>
            ))}
          </nav>
        </aside>

        {/* RIGHT MAIN */}
        <div className="space-y-6">
          {/* Top 10 */}
          {topReports.length > 0 && (
            <section>
              <div className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-400">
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
                      className="flex-shrink-0 rounded-full border border-orange-700/50 bg-orange-900/30
                                 px-3 py-1.5 text-xs text-orange-300 transition-colors
                                 hover:bg-orange-900/50"
                    >
                      {i + 1}. {r.report_name}
                    </Link>
                  );
                })}
              </div>
            </section>
          )}

          {/* Catalog */}
          <section>
            <div className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-400">
              Report catalog · {filtered.length} reports
            </div>
            <ul className="flex flex-col gap-2">
              {filtered.map((r) => (
                <li key={r.report_id}>
                  <Link
                    to={`/domain/${r.workspace_id}?from=${r.report_id}`}
                    className="flex items-center justify-between rounded-lg border border-slate-700
                               bg-slate-800 px-4 py-3.5 transition
                               hover:-translate-y-0.5 hover:border-orange-500 hover:shadow-lg hover:shadow-black/20"
                  >
                    <span className="space-y-0.5">
                      <span className="block font-medium text-gray-100">{r.report_name}</span>
                      <span className="inline-block rounded-full bg-orange-900/30 px-2 py-0.5
                                       text-xs font-medium text-orange-300">
                        {r.workspace_name}
                      </span>
                    </span>
                    <span className="text-slate-500">→</span>
                  </Link>
                </li>
              ))}
              {filtered.length === 0 && (
                <li className="py-6 text-center text-sm text-slate-400">
                  No reports match — try fewer words.
                </li>
              )}
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}
