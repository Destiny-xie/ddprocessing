import { computed } from "vue";
import { defineStore } from "pinia";
import { useLocalStorage } from "@vueuse/core";
import { fetchMeApi, loginApi, logoutApi } from "@/api/auth";
import type { AuthUser } from "@/types/auth";
import { ApiError } from "@/types/api";
import type { UserInfo, LoginPayload } from "@/types/user";
import { registerTokenRefSync, useAuthTokenStorage } from "@/utils/auth";

function toUserInfo(user: AuthUser, roles: string[], permissions: string[]): UserInfo {
  return {
    id: user.id,
    username: user.username,
    display_name: user.display_name,
    email: user.email,
    phone: user.phone,
    status: user.status,
    roles,
    permissions,
  };
}

export const useUserStore = defineStore("user", () => {
  const {
    accessToken,
    refreshToken,
    expiresAt,
    setTokens,
    clear: clearTokens,
  } = useAuthTokenStorage();

  // 让 doRefresh（request.ts）刷新 token 后也能同步更新响应式 ref
  registerTokenRefSync(setTokens);

  const userInfo = useLocalStorage<UserInfo | null>("auth-user", null, {
    serializer: {
      read: (v) => (v ? (JSON.parse(v) as UserInfo) : null),
      write: (v) => JSON.stringify(v),
    },
  });

  const isLoggedIn = computed(() => !!accessToken.value);
  const userId = computed(() => userInfo.value?.id ?? "");
  const displayName = computed(
    () => userInfo.value?.display_name || userInfo.value?.username || ""
  );

  /** 同一会话内 /auth/me 只请求一次，login 与路由守卫共用 */
  let sessionReady: Promise<void> | null = null;

  function resetSessionReady() {
    sessionReady = null;
  }

  async function login(payload: LoginPayload) {
    if (!payload.username.trim() || !payload.password.trim()) {
      throw new Error("账号和密码不能为空");
    }

    const result = await loginApi({
      username: payload.username.trim(),
      password: payload.password,
    });

    setTokens(result.tokens.access_token, result.tokens.refresh_token, result.tokens.expires_at);
    userInfo.value = toUserInfo(result.user, [], []);
    resetSessionReady();
    await ensureSession();
    return userInfo.value;
  }

  async function fetchMe() {
    const result = await fetchMeApi();
    userInfo.value = toUserInfo(result.user, result.roles, result.permissions);
    return userInfo.value;
  }

  async function ensureSession() {
    if (!accessToken.value) return;
    if (!sessionReady) {
      sessionReady = (async () => {
        try {
          await fetchMe();
        } catch (error) {
          resetSessionReady();
          if (error instanceof ApiError) {
            await logout();
          }
          throw error;
        }
      })();
    }
    await sessionReady;
  }

  async function logout() {
    try {
      if (accessToken.value) {
        await logoutApi();
      }
    } catch {
      // 登出接口失败也清本地态
    } finally {
      resetSessionReady();
      clearTokens();
      userInfo.value = null;
    }
  }

  /** 应用启动或路由守卫：复用 ensureSession，避免重复请求 /auth/me */
  async function initSession() {
    await ensureSession();
  }

  return {
    token: accessToken,
    refreshToken,
    expiresAt,
    userInfo,
    isLoggedIn,
    userId,
    displayName,
    login,
    fetchMe,
    logout,
    initSession,
  };
});
