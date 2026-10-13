<template>
  <el-dialog
    v-model="visible"
    class="admin-dialog"
    title="Agent 详情"
    width="520px"
    destroy-on-close
  >
    <div v-loading="loading" class="admin-agent-detail">
      <template v-if="detail">
        <header class="admin-agent-detail__header">
          <div class="admin-agent-detail__title-row">
            <h3>{{ detail.agent.name }}</h3>
            <el-tag
              :type="detail.agent.status === 'active' ? 'success' : 'info'"
              size="small"
              effect="light"
            >
              {{ detail.agent.status }}
            </el-tag>
          </div>
          <code class="admin-agent-detail__code">{{ detail.agent.code }}</code>
        </header>

        <dl class="admin-agent-detail__meta">
          <div class="admin-agent-detail__field">
            <dt>运行时</dt>
            <dd>{{ detail.agent.runtime_provider }}</dd>
          </div>
          <div class="admin-agent-detail__field">
            <dt>排序</dt>
            <dd>{{ detail.agent.sort_order }}</dd>
          </div>
          <div class="admin-agent-detail__field admin-agent-detail__field--full">
            <dt>描述</dt>
            <dd>{{ detail.agent.description || "—" }}</dd>
          </div>
        </dl>

        <section class="admin-agent-detail__links">
          <h4>DeerFlow 链接</h4>
          <div v-if="detail.deerflow_links.length" class="admin-agent-detail__tags">
            <el-tag
              v-for="link in detail.deerflow_links"
              :key="link.id"
              size="small"
              effect="light"
              :type="link.is_default ? 'success' : 'info'"
            >
              {{ link.deerflow_agent_name }} ({{ link.link_role }})
            </el-tag>
          </div>
          <p v-else class="admin-agent-detail__empty">暂无 DeerFlow 链接</p>
        </section>
      </template>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { fetchAdminAgentDetailApi } from "../../api/agent";
import type { AdminAgent, AdminAgentDetail } from "../../types";

const props = defineProps<{
  agent: AdminAgent | null;
}>();

const visible = defineModel<boolean>({ required: true });

const loading = ref(false);
const detail = ref<AdminAgentDetail | null>(null);

watch(visible, async (open) => {
  if (!open || !props.agent) return;

  loading.value = true;
  detail.value = null;
  try {
    detail.value = await fetchAdminAgentDetailApi(props.agent.id);
  } finally {
    loading.value = false;
  }
});
</script>

<style scoped lang="scss">
@use "../../styles/shared";

.admin-agent-detail {
  min-height: 120px;
}

.admin-agent-detail__header {
  padding-bottom: 16px;
  margin-bottom: 18px;
  border-bottom: 1px solid var(--admin-panel-border, var(--color-primary-border));
}

.admin-agent-detail__title-row {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 6px;

  h3 {
    margin: 0;
    font-size: 16px;
    font-weight: 600;
    line-height: 1.4;
    color: var(--text-primary);
  }
}

.admin-agent-detail__code {
  display: inline-block;
  padding: 2px 8px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border-radius: 4px;
}

.admin-agent-detail__meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 20px;
  margin: 0 0 20px;
}

.admin-agent-detail__field {
  min-width: 0;

  dt {
    margin: 0 0 4px;
    font-size: 12px;
    font-weight: 600;
    line-height: 1.4;
    color: var(--text-tertiary);
  }

  dd {
    margin: 0;
    font-size: 13px;
    line-height: 1.5;
    color: var(--text-primary);
    overflow-wrap: break-word;
  }

  &--full {
    grid-column: 1 / -1;
  }
}

.admin-agent-detail__links {
  h4 {
    margin: 0 0 10px;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-primary);
  }
}

.admin-agent-detail__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.admin-agent-detail__empty {
  margin: 0;
  font-size: 13px;
  color: var(--text-tertiary);
}
</style>
