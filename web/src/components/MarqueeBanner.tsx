import { useState } from "react";
import { FEATURES } from "../features";

const BASE_MESSAGES = [
  "🟠 Welcome to ABI Launchpad — your central hub for Power BI reports",
  "📋 Browse the report catalog and launch directly from any domain page",
  "🔧 Reports under maintenance are listed in the Repair section",
  "📚 Training videos are available on each domain page",
  "📊 Use the top 10 bar to jump straight back to your most-used reports",
  "✅ Look out for MDP Data Certified badges — these reports meet our quality standards",
  "🏷️ Domain pages show refresh status so you always know how fresh your data is",
  "🔍 Use the search bar to filter reports by name or workspace instantly",
  "📅 Data refresh times are shown on every report row so you know what's current",
  "🏢 Each domain page represents a business area with its own suite of reports",
  "🎥 Training videos on domain pages help you get the most from each report",
  "📣 MDP Data Certified means the data has been validated by the data engineering team",
  "🔄 Reports refresh on a scheduled basis — check the domain page for the latest status",
  "💡 Can't find a report? Try searching by workspace name or a keyword from the report title",
  "🛠️ Spotted a broken report? Head to the Repair section to log it",
  "📖 The Document Catalog holds guides and reference material for all report areas",
  "🧩 Data lineage icons show you which source systems feed into each report",
  "🌐 Third Party certified reports use data sourced from outside the core MDP platform",
  "⚡ ABI Launchpad is updated nightly — bookmark it as your starting point every morning",
  "📈 Business Domain User Certified reports have been signed off by the domain owner",
  "🗂️ Reports are grouped by domain — browse by area or search across the full catalog",
  "🔔 Check the MDP Status panel for live platform health before running critical reports",
  "🏆 Your top 10 most-launched reports are shown at the top for quick access",
  "🧪 Unknown certification means the report hasn't been reviewed yet — use with care",
  "📦 New reports are added to the catalog as domains onboard onto ABI Launchpad",
  "🔐 ABI Launchpad uses your existing Aggreko login — no separate sign-in required",
];

const MESSAGES = [
  ...BASE_MESSAGES,
  ...(FEATURES.mdpLineage ? ["🔗 Explore MDP Lineage to understand what data powers each report"] : []),
  ...(FEATURES.blog ? ["🤝 Need help? Reach out to the BI team or visit the Blog for the latest updates"] : []),
];

export default function MarqueeBanner() {
  const [visible, setVisible] = useState(
    () => localStorage.getItem("marquee-banner") !== "hidden",
  );

  const hide = () => {
    setVisible(false);
    localStorage.setItem("marquee-banner", "hidden");
  };

  const show = () => {
    setVisible(true);
    localStorage.setItem("marquee-banner", "visible");
  };

  if (!visible) {
    return (
      <div className="flex justify-end">
        <button
          onClick={show}
          className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1
                     text-xs text-slate-400 transition hover:border-orange-500 hover:text-orange-300"
        >
          📢 Show announcements
        </button>
      </div>
    );
  }

  const items = [...MESSAGES, ...MESSAGES];

  return (
    <div className="relative overflow-hidden rounded-lg bg-slate-800 py-2.5">
      <div className="flex animate-marquee whitespace-nowrap hover:[animation-play-state:paused]">
        {items.map((msg, i) => (
          <span key={i} className="mx-10 text-sm text-orange-300">
            {msg}
          </span>
        ))}
      </div>
      <button
        onClick={hide}
        aria-label="Dismiss announcements"
        className="absolute right-2 top-1/2 -translate-y-1/2 rounded px-1.5 py-0.5
                   text-slate-500 transition hover:text-slate-200"
      >
        ✕
      </button>
    </div>
  );
}
