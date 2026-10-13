import { computed } from "vue";
import { useInfiniteQuery, useQueryClient } from "@tanstack/vue-query";
import { ElMessage } from "element-plus";
import { fetchKnowledgeBaseListApi } from "@/api/knowledge";
import { knowledgeKeys } from "@/query/keys";

const PAGE_SIZE = 50;

/** 知识库列表（多页面复用，支持分页加载更多，vue-query 共享缓存） */
export function useKnowledgeBases() {
  const queryClient = useQueryClient();

  const query = useInfiniteQuery({
    queryKey: knowledgeKeys.bases(),
    queryFn: async ({ pageParam }) => {
      try {
        return await fetchKnowledgeBaseListApi({
          pageNumber: pageParam,
          pageSize: PAGE_SIZE,
        });
      } catch (error) {
        ElMessage.error(error instanceof Error ? error.message : "加载知识库失败");
        throw error;
      }
    },
    initialPageParam: 1,
    getNextPageParam: (lastPage, allPages) => {
      const loaded = allPages.reduce((sum, page) => sum + page.infoLists.length, 0);
      if (loaded < Number(lastPage.totalNumber)) {
        return lastPage.pageNumber + 1;
      }
      return undefined;
    },
  });

  const bases = computed(() => query.data.value?.pages.flatMap((page) => page.infoLists) ?? []);
  const loading = computed(() => query.isFetching.value && !query.isFetchingNextPage.value);
  const loadingMore = computed(() => query.isFetchingNextPage.value);
  const hasMore = computed(() => Boolean(query.hasNextPage.value));

  async function loadBases() {
    await queryClient.resetQueries({ queryKey: knowledgeKeys.bases() });
    return bases.value;
  }

  async function loadMore() {
    if (!hasMore.value || loading.value || loadingMore.value) return bases.value;
    try {
      await query.fetchNextPage();
    } catch (error) {
      if (!(error instanceof Error && error.message)) {
        ElMessage.error("加载更多失败");
      }
    }
    return bases.value;
  }

  return { bases, loading, loadingMore, hasMore, loadBases, loadMore };
}
