// Backend bilan aloqa. Token brauzer xotirasida saqlanadi (planshet umumiy bo'lsa — "Chiqish" tugmasi bor).
const TOKEN_KEY = "ustoz_token";

export class ApiError extends Error {
  status: number;
  code?: string;
  data: Record<string, unknown>;

  constructor(status: number, data: Record<string, unknown>) {
    super(ApiError.message(data, status));
    this.status = status;
    this.code = typeof data.code === "string" ? data.code : undefined;
    this.data = data;
  }

  static message(data: Record<string, unknown>, status: number): string {
    if (typeof data.detail === "string") return data.detail;
    const first = Object.values(data)[0];
    if (Array.isArray(first) && typeof first[0] === "string") return first[0];
    if (status === 401 || status === 403) return "Ruxsat yo'q. Qaytadan kiring.";
    if (status >= 500) return "Serverda xatolik. Birozdan keyin urinib ko'ring.";
    return "Xatolik yuz berdi.";
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) window.localStorage.setItem(TOKEN_KEY, token);
  else window.localStorage.removeItem(TOKEN_KEY);
}

type Options = { method?: string; body?: unknown; form?: FormData; auth?: boolean };

export async function api<T = unknown>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  const token = opts.auth === false ? null : getToken();
  if (token) headers.Authorization = `Token ${token}`;
  let body: BodyInit | undefined;
  if (opts.form) body = opts.form;
  else if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.body);
  }
  let res: Response;
  try {
    res = await fetch(`/api/${path.replace(/^\//, "")}`, {
      method: opts.method || (body ? "POST" : "GET"),
      headers,
      body,
    });
  } catch {
    throw new ApiError(0, { detail: "Internet aloqasi yo'q. Tarmoqni tekshiring." });
  }
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  let data: Record<string, unknown> = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text.slice(0, 200) };
  }
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export async function logout() {
  try {
    await api("auth/logout", { method: "POST" });
  } catch {
    /* token allaqachon yaroqsiz bo'lishi mumkin */
  }
  setToken(null);
}
