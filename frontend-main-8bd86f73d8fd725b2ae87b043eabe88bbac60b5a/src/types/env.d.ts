// https://cn.vitejs.dev/guide/env-and-mode

interface ImportMetaEnv {
  /** 应用端口 */
  VITE_APP_PORT: number;
  /** API 基础路径(代理前缀) */
  VITE_APP_BASE_API: string;
  /** API 地址 */
  VITE_APP_API_URL: string;
  /** 业务领域名称，如「航磁」「地震」等，用于 UI 文案 */
  VITE_APP_DOMAIN_NAME?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
