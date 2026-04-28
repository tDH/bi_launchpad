const STYLES: Record<string, { dark: string; light: string }> = {
  "MDP Data Certified": {
    dark:  "border border-green-700/50 bg-green-900/40 text-green-300",
    light: "border border-green-200 bg-green-100 text-green-700",
  },
  "Business Domain User Certified": {
    dark:  "border border-blue-700/50 bg-blue-900/40 text-blue-300",
    light: "border border-blue-200 bg-blue-100 text-blue-700",
  },
  "Third Party": {
    dark:  "border border-amber-700/50 bg-amber-900/40 text-amber-300",
    light: "border border-amber-200 bg-amber-100 text-amber-700",
  },
  Unknown: {
    dark:  "border border-slate-600/50 bg-slate-700/50 text-slate-400",
    light: "border border-gray-200 bg-gray-100 text-gray-500",
  },
};

export default function CertBadge({
  status,
  variant = "light",
}: {
  status: string | null | undefined;
  variant?: "dark" | "light";
}) {
  const key = status && STYLES[status] ? status : "Unknown";
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${STYLES[key][variant]}`}>
      {key}
    </span>
  );
}
