import type { LoginResult, MeResult, RefreshPayload } from "@/types/auth";
import type { LoginPayload } from "@/types/user";
import { request } from "@/utils/request";

export function loginApi(payload: LoginPayload) {
  return request<LoginResult>("/auth/login", {
    method: "POST",
    body: payload,
    skipAuth: true,
  });
}

export function refreshTokenApi(payload: RefreshPayload) {
  return request<LoginResult>("/auth/refresh", {
    method: "POST",
    body: payload,
    skipAuth: true,
  });
}

export function logoutApi() {
  return request<null>("/auth/logout", { method: "POST" });
}

export function fetchMeApi() {
  return request<MeResult>("/auth/me", { method: "GET" });
}
