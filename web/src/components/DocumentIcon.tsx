import { Link } from "react-router-dom";

interface Props {
  reportId: string;
  // TODO: add variant="dark"|"light" following CertBadge pattern if this icon
  // is ever placed in a dark-palette context (e.g. home page). Currently only
  // used on the light domain page so light-mode hover colours are intentional.
}

export default function DocumentIcon({ reportId }: Props) {
  return (
    <Link
      to={`/docs?report=${reportId}`}
      title="View documents for this report"
      aria-label="View documents for this report"
      className="inline-flex h-6 w-6 flex-shrink-0 items-center justify-center
                 rounded text-gray-500 transition hover:bg-gray-100 hover:text-blue-700"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="h-4 w-4"
      >
        <path d="M9 4h7l4 4v12a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" />
        <path d="M5 8v12a2 2 0 0 0 2 2h10" opacity="0.5" />
        <path d="M15 4v5h5" />
      </svg>
    </Link>
  );
}
