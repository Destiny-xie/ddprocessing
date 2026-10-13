<template>
  <div class="demo-layout">
    <header class="demo-layout__header">
      <div class="demo-layout__brand">
        <div class="demo-layout__logo">钻</div>
        <div class="demo-layout__brand-text">
          <span class="demo-layout__title">钻孔数据处理 Agent</span>
          <span class="demo-layout__subtitle">前端演示 · 参考 frontend-main 设计风格</span>
        </div>
      </div>

      <div class="demo-layout__right">
        <el-button size="small" @click="toggleAgent">
          <el-icon class="demo-layout__btn-icon"><ChatDotRound /></el-icon>
          Agent 助手
        </el-button>

        <el-button size="small" @click="logVisible = true">
          <el-icon class="demo-layout__btn-icon"><List /></el-icon>
          处理日志
        </el-button>

        <el-dropdown trigger="click" @command="handleExportCommand">
          <el-button size="small" type="primary">
            <el-icon class="demo-layout__btn-icon"><Download /></el-icon>
            成果交付
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="loc" :icon="Document">钻孔位置表 CSV</el-dropdown-item>
              <el-dropdown-item command="morph" :icon="Document">钻孔形态表 CSV</el-dropdown-item>
              <el-dropdown-item command="sampling" :icon="Document">采样化验表 CSV</el-dropdown-item>
              <el-dropdown-item command="zip" :icon="FolderOpened" divided>成果包（ZIP）</el-dropdown-item>
              <el-dropdown-item command="log" :icon="Memo">处理日志</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <el-avatar :size="30" class="demo-layout__avatar">钻</el-avatar>
      </div>
    </header>

    <div class="demo-layout__body">
      <main class="demo-layout__main">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>

      <!-- Agent 对话侧栏 -->
      <AgentConsole />
    </div>

    <ProcessLogDrawer v-model="logVisible" />
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  ArrowDown,
  ChatDotRound,
  Document,
  Download,
  FolderOpened,
  List,
  Memo,
} from "@element-plus/icons-vue";
import ProcessLogDrawer from "@/components/layout/ProcessLogDrawer.vue";
import AgentConsole from "@/components/agent/AgentConsole.vue";
import { useAgentStore } from "@/stores/agent";
import { useReviewStore, WORKFLOW_INDEX } from "@/stores/review";
import {
  downloadSingleTable,
  downloadPackageZip,
  downloadProcessLog,
} from "@/composables/useExport";

const router = useRouter();
const reviewStore = useReviewStore();
const agentStore = useAgentStore();
const logVisible = ref(false);

function toggleAgent() {
  agentStore.toggleOpen();
}

const STEP_ROUTES: Record<string, string> = {
  structuring: "/structuring",
  "quality-check": "/quality",
  mineralization: "/analysis",
  section: "/section",
};

function handleStepClick(payload: { index: number; id: string }) {
  const route = STEP_ROUTES[payload.id];
  if (route) {
    router.push(route);
  }
}

async function handleExportCommand(command: string) {
  reviewStore.advanceStep(WORKFLOW_INDEX.section);
  if (command === "loc") return downloadSingleTable("location");
  if (command === "morph") return downloadSingleTable("morphology");
  if (command === "sampling") return downloadSingleTable("sampling");
  if (command === "log") return downloadProcessLog();
  if (command === "zip") {
    await downloadPackageZip();
    ElMessage.success("成果包已生成并下载");
  }
}
</script>

<style scoped lang="scss">
.demo-layout {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--bg-page);
}

.demo-layout__header {
  display: flex;
  flex-shrink: 0;
  gap: 20px;
  align-items: center;
  height: 56px;
  padding: 0 20px;
  background: var(--surface-bg);
  border-bottom: 1px solid var(--border-default);
}

.demo-layout__brand {
  display: flex;
  flex-shrink: 0;
  gap: 10px;
  align-items: center;
}

.demo-layout__logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-inverse);
  background: var(--color-primary);
  border-radius: var(--radius-md);
}

.demo-layout__brand-text {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.demo-layout__title {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.2;
  color: var(--text-primary);
}

.demo-layout__subtitle {
  font-size: 11px;
  line-height: 1.2;
  color: var(--text-tertiary);
}

.demo-layout__nav {
  display: flex;
  flex: 1;
  gap: 4px;
  justify-content: center;
  min-width: 0;
}

.demo-layout__nav-item {
  padding: 6px 14px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition:
    color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    color: var(--text-primary);
    background: var(--bg-subtle);
  }

  &--active {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }
}

.demo-layout__right {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
  align-items: center;
}

.demo-layout__review-chips {
  display: flex;
  gap: 4px;
  margin-right: 4px;
}

.demo-layout__review-chip {
  display: inline-flex;
  gap: 3px;
  align-items: center;
  padding: 3px 8px;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  border-radius: var(--radius-full);
  transition: opacity var(--transition-fast);

  &:hover {
    opacity: 0.8;
  }

  &--pending {
    color: var(--text-secondary);
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
  }

  &--approved {
    color: var(--color-success);
    background: var(--color-success-bg);
    border: 1px solid var(--color-success-border);
  }

  &--changes {
    color: var(--color-warning);
    background: var(--color-warning-bg);
    border: 1px solid var(--color-warning-border);
  }
}

.demo-layout__btn-icon {
  margin-right: 4px;
}

.demo-layout__avatar {
  margin-left: 4px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-inverse);
  background: var(--color-primary);
}

.demo-layout__body {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.demo-layout__main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}
</style>
