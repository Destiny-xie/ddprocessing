<template>
  <div class="agent-markdown" v-html="html" />
</template>

<script setup lang="ts">
import { computed } from "vue";
import { renderMarkdown } from "@/utils/markdown";

const props = defineProps<{
  content: string;
}>();

const html = computed(() => renderMarkdown(props.content));
</script>

<style scoped lang="scss">
.agent-markdown {
  max-width: 100%;
  font-size: inherit;
  line-height: inherit;
  overflow-wrap: break-word;

  :deep(p) {
    margin: 0 0 0.75em;

    &:last-child {
      margin-bottom: 0;
    }
  }

  :deep(ul),
  :deep(ol) {
    padding-left: 1.25em;
    margin: 0 0 0.75em;
  }

  :deep(li) {
    margin-bottom: 0.25em;
  }

  :deep(li:last-child) {
    margin-bottom: 0;
  }

  :deep(h1),
  :deep(h2),
  :deep(h3),
  :deep(h4) {
    margin: 0.75em 0 0.5em;
    font-weight: 600;
    line-height: 1.4;
    color: var(--text-primary);

    &:first-child {
      margin-top: 0;
    }
  }

  :deep(h1) {
    font-size: 1.15em;
  }

  :deep(h2) {
    font-size: 1.08em;
  }

  :deep(h3),
  :deep(h4) {
    font-size: 1em;
  }

  :deep(code) {
    padding: 0.1em 0.35em;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.92em;
    background: var(--bg-subtle);
    border-radius: var(--radius-sm);
  }

  :deep(pre) {
    padding: 10px 12px;
    margin: 0 0 0.75em;
    overflow-x: auto;
    background: var(--bg-subtle);
    border: 1px solid var(--border-muted);
    border-radius: var(--radius-md);

    code {
      padding: 0;
      background: transparent;
    }
  }

  :deep(blockquote) {
    padding-left: 12px;
    margin: 0 0 0.75em;
    color: var(--text-secondary);
    border-left: 3px solid var(--color-primary-border);
  }

  :deep(a) {
    color: var(--color-primary);
    text-decoration: none;

    &:hover {
      text-decoration: underline;
    }
  }

  :deep(.agent-markdown__table-wrap) {
    max-width: 100%;
    margin: 0 0 0.75em;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }

  :deep(table) {
    width: max-content;
    min-width: 100%;
    font-size: 0.92em;
    border-collapse: collapse;
  }

  :deep(th),
  :deep(td) {
    padding: 6px 10px;
    text-align: left;
    border: 1px solid var(--border-muted);
  }

  :deep(th) {
    font-weight: 600;
    background: var(--bg-subtle);
  }

  :deep(hr) {
    margin: 0.75em 0;
    border: none;
    border-top: 1px solid var(--border-muted);
  }
}
</style>
