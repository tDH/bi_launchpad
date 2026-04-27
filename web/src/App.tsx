import { Route, Routes } from "react-router-dom";
import { useEffect } from "react";
import { useCurrentUser } from "./auth/useCurrentUser";
import TopNav from "./components/TopNav";
import HomePage from "./pages/HomePage";
import DomainPage from "./pages/DomainPage";
import StubPage from "./pages/StubPage";

export default function App() {
  const { data: user, redirectToLogin, isLoading } = useCurrentUser();

  useEffect(() => {
    if (redirectToLogin) {
      window.location.href = "/api/auth/login";
    }
  }, [redirectToLogin]);

  if (isLoading) return <div className="p-6 text-sm text-gray-500">Signing you in…</div>;
  if (!user) return null;

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <TopNav user={user} />
      <main className="mx-auto max-w-6xl px-6 py-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/domain/:workspaceId" element={<DomainPage />} />
          <Route path="/blog" element={<StubPage title="Blog" />} />
          <Route path="/about" element={<StubPage title="About" />} />
          <Route path="/docs" element={<StubPage title="Documentation" />} />
          <Route path="/game" element={<StubPage title="Game" />} />
          <Route path="/repair" element={<StubPage title="Repair Reports" />} />
        </Routes>
      </main>
    </div>
  );
}
