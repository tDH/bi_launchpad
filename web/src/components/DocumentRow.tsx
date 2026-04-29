import { formatRelative } from "../utils/relativeDate";

interface Props {
  documentName: string;
  sharepointUrl: string;
  docType: string;
  workspaceName: string;
  reportName: string;
  modifiedAt: string;
}

export default function DocumentRow({
  documentName,
  sharepointUrl,
  docType,
  workspaceName,
  reportName,
  modifiedAt,
}: Props) {
  return (
    <a
      href={sharepointUrl}
      target="_blank"
      rel="noopener noreferrer"
      className="flex items-center justify-between gap-4 rounded-lg border border-slate-700
                 bg-slate-800 px-4 py-3.5 transition
                 hover:-translate-y-0.5 hover:border-orange-500 hover:shadow-lg hover:shadow-black/20"
    >
      <div className="flex min-w-0 flex-1 items-center gap-3">
        <FileTypeIcon type={docType} />
        <span className="truncate font-medium text-gray-100">{documentName}</span>
      </div>

      <div className="flex flex-shrink-0 items-center gap-2">
        <span className="rounded-full bg-orange-900/30 px-2 py-0.5 text-xs font-medium text-orange-300">
          {workspaceName}
        </span>
        <span className="text-slate-500">·</span>
        <span className="rounded-full bg-slate-700 px-2 py-0.5 text-xs text-slate-300">
          {reportName}
        </span>
      </div>

      <span className="hidden flex-shrink-0 text-xs text-slate-400 sm:inline">
        Modified {formatRelative(modifiedAt)}
      </span>
    </a>
  );
}

const TYPE_COLORS: Record<string, string> = {
  docx: "text-blue-400",
  pptx: "text-orange-400",
  xlsx: "text-green-400",
  pdf: "text-red-400",
  other: "text-slate-400",
};

function FileTypeIcon({ type }: { type: string }) {
  const color = TYPE_COLORS[type] ?? TYPE_COLORS.other;
  const label = (type || "doc").toUpperCase().slice(0, 4);
  return (
    <span
      aria-label={`${type} document`}
      className={`flex h-7 w-7 flex-shrink-0 items-center justify-center rounded
                  border border-slate-600 bg-slate-900 text-[9px] font-bold ${color}`}
    >
      {label}
    </span>
  );
}
