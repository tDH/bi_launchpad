import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api/client";

export interface CurrentUser {
  email: string;
  display_name: string;
}

export function useCurrentUser() {
  const query = useQuery({
    queryKey: ["me"],
    queryFn: () => apiFetch<CurrentUser>("/api/me"),
    retry: false,
  });
  const redirectToLogin =
    query.isError &&
    (query.error as Error & { status?: number }).status === 401;
  return { ...query, redirectToLogin };
}
