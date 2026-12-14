export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export function mediaUrl(path?: string | null): string | null {
  if (!path) return null;
  if (path.startsWith("http")) return path;
  if (path.startsWith("/")) return `${API_BASE}${path}`;
  return `${API_BASE}/media/${path.replace(/^media\//, "")}`;
}

export async function fetchApi<T>(endpoint: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...init,
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`API ${endpoint} failed with ${res.status}`);
  }
  return res.json() as Promise<T>;
}
