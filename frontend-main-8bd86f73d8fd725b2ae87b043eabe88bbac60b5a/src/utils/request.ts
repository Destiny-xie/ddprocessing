import type { ApiEnvelope } from "@/types/api";
import { ApiError } from "@/types/api";
import type { LoginResult } from "@/types/auth";
import {
  clearAuthTokens,
  getAccessToken,
  getRefreshToken,
  isAccessTokenExpired,
  setAuthTokens,
} from "@/utils/auth";

export interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** GET 查询参数，undefined / null / 空字符串会被忽略 */
  params?: object;
  /** 不注入 Bearer（登录、刷新等） */
  skipAuth?: boolean;
  /** 跳过重试刷新，防止递归 */
  skipRefresh?: boolean;
}

let refreshPromise: Promise<void> | null = null;

function appendSearchParams(path: string, params?: object): string {
  if (!params) return path;

  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
      search.set(key, String(value));
    }
  }

  const qs = search.toString();
  return qs ? `${path}?${qs}` : path;
}

function buildUrl(path: string, params?: object): string {
  const base = import.meta.env.VITE_APP_BASE_API;
  if (path.startsWith("http")) return appendSearchParams(path, params);
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${base}${appendSearchParams(normalizedPath, params)}`;
}

async function parseEnvelope<T>(response: Response): Promise<ApiEnvelope<T>> {
  const requestId = response.headers.get("X-Request-ID") ?? undefined;
  let envelope: ApiEnvelope<T>;

  try {
    envelope = (await response.json()) as ApiEnvelope<T>;
  } catch {
    throw new ApiError("响应解析失败", response.status, requestId);
  }

  if (envelope.status === "error") {
    throw new ApiError(envelope.message, envelope.code, requestId);
  }

  return envelope;
}

async function doRefresh(): Promise<void> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    throw new ApiError("Invalid refresh token", 500);
  }

  const response = await fetch(buildUrl("/auth/refresh"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  const envelope = await parseEnvelope<LoginResult>(response);
  const { tokens } = envelope.data;
  setAuthTokens(tokens.access_token, tokens.refresh_token, tokens.expires_at);
}

async function refreshAccessToken(): Promise<void> {
  if (!refreshPromise) {
    refreshPromise = doRefresh().finally(() => {
      refreshPromise = null;
    });
  }
  await refreshPromise;
}

function shouldRetryWithRefresh(error: ApiError, skipRefresh?: boolean): boolean {
  if (skipRefresh) return false;
  return (
    error.message === "Authentication is required" || error.message === "Invalid refresh token"
  );
}

function redirectToLogin() {
  clearAuthTokens();
  const base = import.meta.env.BASE_URL;
  const isAdmin = window.location.pathname.includes("/admin");
  const segment = isAdmin ? "admin/login" : "login";
  const loginPath = base.endsWith("/") ? `${base}${segment}` : `${base}/${segment}`;
  window.location.href = loginPath;
}

/**
 * 统一 JSON API 请求：自动解 envelope、注入 Bearer、失败时尝试刷新 token。
 * 发请求前若检测到 access token 已到期（提前 60s），会主动刷新以避免不必要的 401。
 */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, skipAuth, skipRefresh, headers: customHeaders, params, ...rest } = options;

  // 主动刷新：token 存在且即将过期时提前换新，避免发出必然 401 的请求
  if (!skipAuth && !skipRefresh && getAccessToken() && isAccessTokenExpired()) {
    try {
      await refreshAccessToken();
    } catch {
      redirectToLogin();
      throw new ApiError("Authentication is required", 401);
    }
  }

  const headers = new Headers(customHeaders);
  if (body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (!skipAuth) {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  const response = await fetch(buildUrl(path, params), {
    ...rest,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  try {
    const envelope = await parseEnvelope<T>(response);
    return envelope.data;
  } catch (error) {
    if (error instanceof ApiError && shouldRetryWithRefresh(error, skipRefresh)) {
      try {
        await refreshAccessToken();
        return request<T>(path, { ...options, skipRefresh: true });
      } catch {
        redirectToLogin();
        throw error;
      }
    }
    throw error;
  }
}

/** 健康检查等无需 envelope 解包的简单 GET */
export async function requestRaw(path: string, options: RequestOptions = {}): Promise<Response> {
  const { body, skipAuth, headers: customHeaders, params, ...rest } = options;
  const headers = new Headers(customHeaders);

  if (!skipAuth) {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  return fetch(buildUrl(path, params), {
    ...rest,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
}
