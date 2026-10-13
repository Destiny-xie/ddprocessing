<template>
  <div class="std-table">
    <div class="std-table__toolbar">
      <el-input
        v-model="search"
        size="small"
        clearable
        :placeholder="`搜索 ${columns.length} 个字段…`"
        style="width: 260px"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <span class="std-table__count">{{ filteredRows.length }} 行</span>
      <div class="std-table__toolbar-right">
        <el-button size="small" @click="emit('export')">
          <el-icon class="std-table__btn-icon"><Download /></el-icon>
          导出 CSV
        </el-button>
        <el-button v-if="editable" size="small" @click="toggleEditAll">
          {{ editAll ? "退出编辑" : "批量编辑" }}
        </el-button>
      </div>
    </div>

    <div class="std-table__scroll">
      <el-table
        :data="pagedRows"
        row-key="id"
        size="small"
        :row-class-name="rowClassName"
        :default-sort="defaultSort"
        height="420"
        @sort-change="handleSortChange"
        @cell-click="handleCellClick"
      >
        <el-table-column
          v-for="col in columns"
          :key="col.key"
          :prop="col.key"
          :label="col.label"
          :sortable="col.sortable ? 'custom' : false"
          :width="col.width"
          :min-width="col.minWidth"
        >
          <template #default="{ row }">
            <el-input
              v-if="isEditingCell(row, col) && col.editable"
              v-model="editBuffer"
              size="small"
              autofocus
              @blur="finishEdit(row, col)"
              @keyup.enter="finishEdit(row, col)"
            />
            <span
              v-else
              class="std-table__cell"
              :class="{
                'std-table__cell--edited': isEdited(row, col),
                'std-table__cell--editable': col.editable,
              }"
            >
              {{ formatCell(row, col) }}
            </span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="std-table__footer">
      <span class="std-table__tip">
        <el-icon><InfoFilled /></el-icon>
        单击可编辑单元格可修改；修改会立即反映到下游质控与统计。
      </span>
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        background
        small
        layout="total, sizes, prev, pager, next"
        :total="filteredRows.length"
        :page-sizes="[20, 50, 100, 200]"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { ElMessage } from "element-plus";
import { Download, InfoFilled, Search } from "@element-plus/icons-vue";

export interface StdColumn {
  key: string;
  label: string;
  width?: number;
  minWidth?: number;
  sortable?: boolean;
  editable?: boolean;
  type?: "text" | "number";
  digits?: number;
}

const props = withDefaults(
  defineProps<{
    columns: StdColumn[];
    rows: Record<string, any>[];
    rowKey?: string;
    highlightIds?: number[];
    editable?: boolean;
    defaultSort?: { prop: string; order: "ascending" | "descending" };
  }>(),
  {
    rowKey: "id",
    highlightIds: () => [],
    editable: true,
    defaultSort: undefined,
  }
);

const emit = defineEmits<{
  export: [];
}>();

const search = ref("");
const page = ref(1);
const pageSize = ref(50);
const sortKey = ref<string>(props.defaultSort?.prop ?? "");
const sortOrder = ref<"ascending" | "descending">(props.defaultSort?.order ?? "ascending");
const editing = ref<{ rowId: number; key: string } | null>(null);
const editBuffer = ref("");
const editAll = ref(false);
const editedCells = ref<Set<string>>(new Set());

const filteredRows = computed(() => {
  const kw = search.value.trim().toLowerCase();
  let rows = props.rows;
  if (kw) {
    rows = rows.filter((row) =>
      props.columns.some((col) => {
        const v = row[col.key];
        if (v == null) return false;
        return String(v).toLowerCase().includes(kw);
      })
    );
  }
  if (sortKey.value) {
    const key = sortKey.value;
    const dir = sortOrder.value === "ascending" ? 1 : -1;
    rows = [...rows].sort((a, b) => {
      const av = a[key];
      const bv = b[key];
      if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
      return String(av ?? "").localeCompare(String(bv ?? ""), "zh-Hans-CN") * dir;
    });
  }
  return rows;
});

const pagedRows = computed(() => {
  const start = (page.value - 1) * pageSize.value;
  return filteredRows.value.slice(start, start + pageSize.value);
});

function formatCell(row: Record<string, any>, col: StdColumn): string {
  const v = row[col.key];
  if (v == null || v === "") return "—";
  if (col.type === "number" && typeof v === "number") {
    return v.toLocaleString("zh-CN", { maximumFractionDigits: col.digits ?? 2 });
  }
  return String(v);
}

function rowClassName({ row }: { row: Record<string, any> }) {
  const id = row[props.rowKey];
  return props.highlightIds.includes(Number(id)) ? "std-table__row--highlight" : "";
}

function handleSortChange({ prop, order }: { prop: string; order: "ascending" | "descending" | null }) {
  if (!prop) return;
  sortKey.value = prop;
  sortOrder.value = order ?? "ascending";
  page.value = 1;
}

function handleCellClick(row: Record<string, any>, column: any) {
  const col = props.columns.find((c) => c.key === column.property);
  if (!col?.editable || !props.editable) return;
  editing.value = { rowId: Number(row[props.rowKey]), key: col.key };
  editBuffer.value = String(row[col.key] ?? "");
}

function isEditingCell(row: Record<string, any>, col: StdColumn): boolean {
  return (
    editing.value !== null &&
    editing.value.rowId === Number(row[props.rowKey]) &&
    editing.value.key === col.key
  );
}

function finishEdit(row: Record<string, any>, col: StdColumn) {
  if (!editing.value) return;
  const raw = editBuffer.value;
  let val: string | number = raw;
  if (col.type === "number") {
    const num = Number(raw);
    val = Number.isFinite(num) ? num : row[col.key];
  }
  if (String(val) !== String(row[col.key])) {
    row[col.key] = val;
    editedCells.value.add(`${row[props.rowKey]}:${col.key}`);
    ElMessage.success(`已更新 ${col.label}`);
  }
  editing.value = null;
}

function isEdited(row: Record<string, any>, col: StdColumn): boolean {
  return editedCells.value.has(`${row[props.rowKey]}:${col.key}`);
}

function toggleEditAll() {
  editAll.value = !editAll.value;
  ElMessage.info(editAll.value ? "已进入批量编辑模式：点击单元格编辑" : "已退出批量编辑模式");
}
</script>

<style scoped lang="scss">
.std-table {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.std-table__toolbar {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 0 0 10px;
}

.std-table__count {
  font-size: 12px;
  color: var(--text-tertiary);
}

.std-table__toolbar-right {
  display: flex;
  gap: 8px;
  margin-left: auto;
}

.std-table__scroll {
  min-width: 0;
  overflow: auto;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.std-table__cell {
  display: block;
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;

  &--editable {
    cursor: text;

    &:hover {
      color: var(--color-primary);
      background: var(--color-primary-bg);
      border-radius: var(--radius-sm);
    }
  }

  &--edited {
    color: var(--color-success);
  }
}

.std-table__footer {
  display: flex;
  gap: 16px;
  align-items: center;
  justify-content: space-between;
  padding-top: 10px;
}

.std-table__tip {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  font-size: 11px;
  color: var(--text-tertiary);
}

.std-table__btn-icon {
  margin-right: 4px;
}

:deep(.std-table__row--highlight) {
  background: var(--color-warning-bg) !important;

  &:hover {
    background: var(--color-warning-bg) !important;
  }

  .std-table__cell {
    color: var(--color-warning);
  }
}

:deep(.el-table) {
  --el-table-header-bg-color: var(--bg-subtle);
  --el-table-row-hover-bg-color: var(--color-primary-bg);
  --el-table-border-color: var(--border-muted);
  --el-table-header-text-color: var(--text-tertiary);

  font-size: 12px;

  th.el-table__cell {
    font-weight: 500;
  }
}
</style>
