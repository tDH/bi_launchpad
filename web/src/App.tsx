import { Route, Routes } from "react-router-dom";
import { useEffect } from "react";
import { useCurrentUser } from "./auth/useCurrentUser";
import HomePage from "./pages/HomePage";
import DomainPage from "./pages/DomainPage";
import DocumentCatalogPage from "./pages/DocumentCatalogPage";
import StubPage from "./pages/StubPage";
import { FEATURES } from "./features";

export default function App() {
  const { data: _user, redirectToLogin, isLoading } = useCurrentUser();

  useEffect(() => {
    if (redirectToLogin) {
      window.location.href = "/api/auth/login";
    }
  }, [redirectToLogin]);

  if (isLoading) return <div className="p-6 text-sm text-gray-500">Signing you in…</div>;
  if (!_user) return null;

  return (
    <div className="min-h-screen bg-slate-900 text-gray-100">
      <main className="mx-auto max-w-6xl px-6 py-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/domain/:workspaceId" element={<DomainPage />} />
          {FEATURES.blog && <Route path="/blog" element={<StubPage title="Blog" />} />}
          {FEATURES.mdpLineage && <Route path="/about" element={<StubPage title="MDP Lineage" />} />}
          <Route path="/docs" element={<DocumentCatalogPage />} />
          <Route path="/repair" element={<StubPage title="Repair" />} />
        </Routes>
      </main>
    </div>
  );
}
