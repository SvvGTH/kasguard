export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8100";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getToken(): string | null {
  return typeof window === "undefined" ? null : localStorage.getItem("am_token");
}
export function setToken(t: string | null) {
  if (t) localStorage.setItem("am_token", t);
  else localStorage.removeItem("am_token");
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown } = {}): Promise<T> {
  const token = getToken();
  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      method: opts.method || (opts.body ? "POST" : "GET"),
      headers: {
        ...(opts.body ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: "Bearer " + token } : {}),
      },
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new ApiError(0, "server_unreachable");
  }
  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!res.ok) {
    const detail = data && typeof data === "object" ? data.detail : data;
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data as T;
}

export async function downloadCsv() {
  const token = getToken();
  const res = await fetch(API_URL + "/api/history.csv", { headers: token ? { Authorization: "Bearer " + token } : {} });
  const blob = await res.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "agent-market-history.csv";
  a.click();
  URL.revokeObjectURL(a.href);
}

export async function sha256Hex(text: string): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Numbers follow the page language (set on <html lang>), not the computer's locale.
export const fmtKas = (n: number | null | undefined) => {
  if (n == null) return "-";
  const lang = typeof document !== "undefined" && document.documentElement.lang === "fr" ? "fr-FR" : "en-GB";
  return n.toLocaleString(lang, { maximumFractionDigits: 4 });
};
export const fmtDate = (ts: number, lang = "en") =>
  new Date(ts * 1000).toLocaleString(lang === "fr" ? "fr-FR" : "en-GB", { dateStyle: "medium", timeStyle: "short" });
