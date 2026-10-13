import { useLocalStorage } from "@vueuse/core";

export const AUTH_ACCESS_TOKEN_KEY = "auth-access-token";
export const AUTH_REFRESH_TOKEN_KEY = "auth-refresh-token";
export const AUTH_EXPIRES_AT_KEY = "auth-expires-at";

/** @deprecated 兼容旧 key，读写均映射到 access token */
export const AUTH_TOKEN_KEY = AUTH_ACCESS_TOKEN_KEY;

// ─────────────────────────────────────────────────────────────────────────────
// 模块级内存缓存（主要数据源）
//
// 背景：request.ts 中的 getAccessToken() 需要在发请求时同步读取 token。
// 若仅依赖 localStorage，会出现两类问题：
//   1. VueUse useLocalStorage 通过 watch(flush:'sync') 写 localStorage，
//      极端情况下（storage 配额/被禁）VueUse 会吞掉异常，ref 有值而
//      localStorage 无值，导致 getAccessToken() 返回空串。
//   2. doRefresh 调用 setAuthTokens 只写 localStorage，不更新 VueUse ref，
//      造成 userStore.token.value 与实际 token 不一致。
//
// 解决方案：以模块级变量作为唯一真值，localStorage 仅用于跨页面持久化。
// ─────────────────────────────────────────────────────────────────────────────
let _memAccessToken = "";
let _memRefreshToken = "";
let _memExpiresAt = "";

// 页面刷新后从 localStorage 恢复
try {
  _memAccessToken = localStorage.getItem(AUTH_ACCESS_TOKEN_KEY) ?? "";
  _memRefreshToken = localStorage.getItem(AUTH_REFRESH_TOKEN_KEY) ?? "";
  _memExpiresAt = localStorage.getItem(AUTH_EXPIRES_AT_KEY) ?? "";
} catch {
  // localStorage 不可用（隐私模式 / 配额）时忽略，保留内存默认值
}

// ─── 读取（request.ts 调用）────────────────────────────────────────────────

export function getAccessToken(): string {
  return _memAccessToken;
}

export function getRefreshToken(): string {
  return _memRefreshToken;
}

export function getExpiresAt(): string {
  return _memExpiresAt;
}

/** access token 是否已过期（提前 60s 视为过期，供主动刷新使用） */
export function isAccessTokenExpired(): boolean {
  if (!_memExpiresAt) return false;
  return Date.now() >= new Date(_memExpiresAt).getTime() - 60_000;
}

// ─── Vue reactive refs 同步回调 ─────────────────────────────────────────────
//
// doRefresh（request.ts）在无法导入 Pinia store 的情况下，通过此回调把
// 新 token 同步回 useAuthTokenStorage 的 VueUse ref，保证 isLoggedIn 等
// 计算属性能及时响应。useUserStore 初始化时调用 registerTokenRefSync 注入。
// ────────────────────────────────────────────────────────────────────────────
type TokenSyncCallback = (access: string, refresh: string, expires: string) => void;
let _vueRefSync: TokenSyncCallback | null = null;

export function registerTokenRefSync(callback: TokenSyncCallback) {
  _vueRefSync = callback;
}

// ─── 写入（doRefresh / useAuthTokenStorage 调用）────────────────────────────

/**
 * 更新内存缓存 + 持久化到 localStorage + 同步 Vue reactive refs。
 * 由 doRefresh（request.ts）在 token 刷新成功后调用。
 */
export function setAuthTokens(accessToken: string, refreshToken: string, expiresAt: string) {
  _memAccessToken = accessToken;
  _memRefreshToken = refreshToken;
  _memExpiresAt = expiresAt;
  try {
    localStorage.setItem(AUTH_ACCESS_TOKEN_KEY, accessToken);
    localStorage.setItem(AUTH_REFRESH_TOKEN_KEY, refreshToken);
    localStorage.setItem(AUTH_EXPIRES_AT_KEY, expiresAt);
  } catch {
    // localStorage 不可用时忽略，内存缓存仍已更新
  }
  // 同步 Vue reactive refs（useAuthTokenStorage.setTokens 内部不会再调用
  // setAuthTokens，不会产生循环调用）
  _vueRefSync?.(accessToken, refreshToken, expiresAt);
}

/**
 * 清除内存缓存 + localStorage。
 * 由 redirectToLogin（request.ts）调用。
 */
export function clearAuthTokens() {
  _memAccessToken = "";
  _memRefreshToken = "";
  _memExpiresAt = "";
  try {
    localStorage.removeItem(AUTH_ACCESS_TOKEN_KEY);
    localStorage.removeItem(AUTH_REFRESH_TOKEN_KEY);
    localStorage.removeItem(AUTH_EXPIRES_AT_KEY);
  } catch {
    // localStorage 不可用时忽略，内存缓存仍已清空
  }
}

/** @deprecated 使用 getAccessToken */
export function getAuthToken(): string {
  return getAccessToken();
}

// ─── VueUse reactive storage（供 Pinia store 的响应式状态使用）──────────────

export function useAuthTokenStorage() {
  const accessToken = useLocalStorage(AUTH_ACCESS_TOKEN_KEY, "");
  const refreshToken = useLocalStorage(AUTH_REFRESH_TOKEN_KEY, "");
  const expiresAt = useLocalStorage(AUTH_EXPIRES_AT_KEY, "");

  /**
   * 同时更新：
   *   1. 模块级内存缓存（保证 getAccessToken() 立即可读）
   *   2. VueUse reactive ref（保证响应式 isLoggedIn 等正确）
   *   3. localStorage（通过 VueUse watcher 持久化）
   *
   * 注意：此处不调用 setAuthTokens，避免通过 _vueRefSync 形成循环调用。
   */
  function setTokens(access: string, refresh: string, expires: string) {
    _memAccessToken = access;
    _memRefreshToken = refresh;
    _memExpiresAt = expires;
    accessToken.value = access;
    refreshToken.value = refresh;
    expiresAt.value = expires;
  }

  /**
   * 清空内存缓存 + reactive ref（localStorage 由 VueUse watcher 清除）。
   */
  function clear() {
    _memAccessToken = "";
    _memRefreshToken = "";
    _memExpiresAt = "";
    accessToken.value = "";
    refreshToken.value = "";
    expiresAt.value = "";
  }

  return { accessToken, refreshToken, expiresAt, setTokens, clear };
}
