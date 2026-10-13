import { ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

/**
 * 将页面子 Tab 与路由 query.tab 双向同步：
 *   - Agent 侧「查看详情」跳转 /xx?tab=yy 时，页面自动切到对应子 Tab；
 *   - 手动点击子 Tab 时，同步回写路由 query，保证录屏/分享链接可复现。
 */
export function useRouteTab<T extends string>(validKeys: readonly T[], fallback: T) {
  const route = useRoute();
  const router = useRouter();

  function parse(raw: unknown): T {
    return typeof raw === "string" && (validKeys as readonly string[]).includes(raw)
      ? (raw as T)
      : fallback;
  }

  const activeTab = ref<T>(parse(route.query.tab));

  watch(
    () => route.query.tab,
    (v) => {
      activeTab.value = parse(v);
    }
  );

  function setTab(key: string) {
    const parsed = parse(key);
    if (activeTab.value === parsed) return;
    activeTab.value = parsed;
    router.replace({ query: { ...route.query, tab: parsed } });
  }

  return { activeTab, setTab };
}
