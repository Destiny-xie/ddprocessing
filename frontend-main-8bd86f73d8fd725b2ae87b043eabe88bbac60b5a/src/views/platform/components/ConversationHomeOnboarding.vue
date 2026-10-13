<template>
  <div class="task-onboarding">
    <ol class="task-onboarding__steps" aria-label="开始使用流程">
      <li
        v-for="step in steps"
        :key="step.key"
        class="task-onboarding__step"
        :class="`task-onboarding__step--${step.status}`"
      >
        <span class="task-onboarding__step-marker" aria-hidden="true">
          <el-icon v-if="step.status === 'done'"><Check /></el-icon>
          <span v-else>{{ step.index }}</span>
        </span>
        <span class="task-onboarding__step-label">{{ step.label }}</span>
      </li>
    </ol>

    <div class="task-onboarding__panel">
      <div class="task-onboarding__icon" aria-hidden="true">
        <el-icon><component :is="panel.icon" /></el-icon>
      </div>

      <div class="task-onboarding__content">
        <h2 class="task-onboarding__title">{{ panel.title }}</h2>
        <p class="task-onboarding__desc">{{ panel.desc }}</p>

        <!-- 选择项目 -->
        <div v-if="stage === 'select-project'" class="task-onboarding__project-list">
          <button
            v-for="project in projects"
            :key="project.id"
            type="button"
            class="task-onboarding__project-item"
            @click="emit('select-project', project.id)"
          >
            <span class="task-onboarding__project-name">{{ project.name }}</span>
            <span class="task-onboarding__project-code">{{ project.code }}</span>
          </button>
        </div>

        <div v-else class="task-onboarding__actions">
          <el-button type="primary" size="large" @click="emit('primary-action')">
            <el-icon v-if="panel.actionIcon"><component :is="panel.actionIcon" /></el-icon>
            {{ panel.actionLabel }}
          </el-button>
          <p v-if="panel.hint" class="task-onboarding__hint">{{ panel.hint }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { ChatDotRound, Check, FolderOpened } from "@element-plus/icons-vue";
import { domainLabels } from "@/config/domain";
import type { Project } from "@/types/project";

export type ConversationHomeOnboardingStage = "no-project" | "select-project" | "no-conversation";

const props = defineProps<{
  stage: ConversationHomeOnboardingStage;
  projects?: Project[];
  taskTitle?: string;
}>();

const emit = defineEmits<{
  "primary-action": [];
  "select-project": [projectId: string];
}>();

const steps = computed(() => {
  const stage = props.stage;
  const projectDone = stage === "no-conversation";

  return [
    {
      key: "project",
      index: 1,
      label: "创建项目",
      status: projectDone ? "done" : "current",
    },
    {
      key: "conversation",
      index: 2,
      label: "开始会话",
      status: projectDone ? "current" : "pending",
    },
  ] as const;
});

const panel = computed(() => {
  switch (props.stage) {
    case "no-project":
      return {
        icon: FolderOpened,
        title: "先创建一个项目",
        desc: `项目是${domainLabels.data}的组织单元。创建项目后，即可发送指令让智能体开始处理。`,
        actionLabel: "创建项目",
        actionIcon: null,
        hint: "也可以在下方输入框描述目标，由智能体引导创建",
      };
    case "select-project":
      return {
        icon: FolderOpened,
        title: "选择一个项目",
        desc: `选择一个项目以继续处理${domainLabels.data}。`,
        actionLabel: "",
        actionIcon: null,
        hint: "",
      };
    case "no-conversation":
      return {
        icon: ChatDotRound,
        title: "发送指令，开始智能体处理",
        desc: `发送处理指令或上传${domainLabels.data}，智能体将自动规划处理流程，必要时创建任务并转交专业处理。`,
        actionLabel: "聚焦输入框",
        actionIcon: ChatDotRound,
        hint: "首条消息发送后将自动创建会话并进入工作台",
      };
  }
});
</script>

<style scoped lang="scss">
.task-onboarding {
  margin-bottom: 24px;
  text-align: left;
}

.task-onboarding__steps {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  padding: 0;
  margin: 0 0 16px;
  list-style: none;
}

.task-onboarding__step {
  display: flex;
  flex: 1;
  gap: 8px;
  align-items: center;
  min-width: 0;
  padding: 10px 12px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);

  &--current {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);

    .task-onboarding__step-marker {
      color: var(--text-inverse);
      background: var(--color-primary);
    }

    .task-onboarding__step-label {
      font-weight: 600;
      color: var(--color-primary);
    }
  }

  &--done {
    .task-onboarding__step-marker {
      color: var(--color-success);
      background: var(--color-success-bg);
      border: 1px solid var(--color-success-border);
    }

    .task-onboarding__step-label {
      color: var(--text-secondary);
    }
  }

  &--pending {
    opacity: 0.72;

    .task-onboarding__step-marker {
      color: var(--text-tertiary);
      background: var(--bg-subtle);
    }

    .task-onboarding__step-label {
      color: var(--text-tertiary);
    }
  }
}

.task-onboarding__step-marker {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  font-size: 12px;
  font-weight: 600;
  border-radius: 50%;
}

.task-onboarding__step-label {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 12px;
  white-space: nowrap;
}

.task-onboarding__panel {
  display: flex;
  gap: 16px;
  padding: 20px 22px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xl);
  box-shadow: var(--surface-shadow-md);
}

.task-onboarding__icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  font-size: 22px;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border-radius: var(--radius-lg);
}

.task-onboarding__content {
  flex: 1;
  min-width: 0;
}

.task-onboarding__title {
  margin: 0 0 6px;
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.task-onboarding__desc {
  margin: 0 0 16px;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text-secondary);
}

.task-onboarding__actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: flex-start;
}

.task-onboarding__hint {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-tertiary);
}

.task-onboarding__project-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.task-onboarding__project-item {
  display: flex;
  gap: 10px;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 10px 12px;
  text-align: left;
  cursor: pointer;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast),
    box-shadow var(--transition-fast);

  &:hover {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
    box-shadow: var(--surface-shadow-sm);
  }
}

.task-onboarding__project-name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
}

.task-onboarding__project-code {
  flex-shrink: 0;
  padding: 2px 6px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--surface-bg);
  border-radius: var(--radius-sm);
}

@media (max-width: 768px) {
  .task-onboarding__steps {
    flex-direction: column;
    align-items: stretch;
  }

  .task-onboarding__panel {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
