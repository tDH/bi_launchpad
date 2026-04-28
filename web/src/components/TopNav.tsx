import { Link } from "react-router-dom";
import type { CurrentUser } from "../auth/useCurrentUser";

export default function TopNav({ user }: { user: CurrentUser }) {
  return (
    <header className="border-b border-gray-200 bg-white shadow-sm">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3 text-sm">
        <Link to="/" className="font-semibold text-orange-600">ABI Launchpad</Link>
        <nav className="flex gap-4 text-gray-600">
          <Link to="/blog">Blog</Link>
          <Link to="/about">About</Link>
          <Link to="/docs">Docs</Link>
          <Link to="/game">Game</Link>
          <Link to="/repair">Repair</Link>
          <span className="text-gray-400">·</span>
          <span>👤 {user.display_name}</span>
          <a href="/api/auth/logout" className="text-gray-400 hover:underline">Sign out</a>
        </nav>
      </div>
    </header>
  );
}
