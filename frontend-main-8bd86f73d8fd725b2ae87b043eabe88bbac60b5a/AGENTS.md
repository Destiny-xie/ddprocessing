# Agent 开发指南

面向本仓库 AI Agent 与开发者的协作约定。

**产品**：B2B Agent 平台 — **Portal**（业务对话）+ **Admin**（运营后台）。  
**技术栈**：Vue 3 + TypeScript + Vite + Element Plus + Pinia + VueUse + UnoCSS + SCSS。

---

## 1. 产品形态

### 1.1 Portal（对话 Agent）

两种布局，按业务状态切换，不要另造第三种骨架：

| 形态 | 何时 | 结构 |
|------|------|------|
| 普通问答 | 无 Workbench 数据 | `ConversationAgentPanel` 为主，对话流居中/展开 |
| 左右分栏 | 会话产生 Workbench / 历史 latest 有 data | **左**对话 · **右**结果卡片区（`WorkbenchPageLayout` 等） |

分栏由 `ConversationHomeView` 的 `workbenchSplitOpen` 控制；右侧展示步骤、指标、图表、表格等结构化结果，不要把大块数据塞进聊天气泡。

对话能力优先复用：`ConversationAgentPanel`、`TiptapComposer`、`HarnessConfirmationCard`、`AgentMarkdown`、各类 `Agent*Card`，以及 `useConversationWorkspace` / `useConversationSSE` / `useArtifactPreview`。

### 1.2 Admin（后台）

独立模块 `src/modules/admin/`：侧栏 + 列表/表单页。优先用 `AdminLayout`、`AdminListPage`、`AdminPageToolbar`、`AdminPagePagination` 及已有 Dialog，勿在 Portal 组件里硬塞管理能力。

### 1.3 视觉基调

全站浅色清爽 B2B（Cal.com 白底中性 + Coinbase 信任蓝，详见根目录 `DESIGN.md`）。颜色只用 `src/styles/variables.scss`，禁止硬编码色值、禁止默认暗色主题、禁止蓝紫品牌渐变。

| 变量 | 用途 |
|------|------|
| `--color-primary*` | 信任蓝主色与交互态 |
| `--surface-bg` / `--bg-subtle` / `--bg-muted` | 面板、次级背景 |
| `--text-primary` → `--text-tertiary` | 文字层级 |
| `--content-bg` / `--border-default` | 页面底、边框 |
| `--sidebar-*` | 浅色侧栏（与内容区同属浅色体系） |

组件内 `<style scoped lang="scss">`；模块共享样式放该模块 `styles/`。布局优先 UnoCSS（见 `uno.config.ts`），复杂样式用 SCSS。

---

## 2. 组件与目录

### 2.1 选型顺序

1. **仓库已有封装**（`src/components/`、`composables/`、同模块 `components/`、`modules/admin/`）
2. **Element Plus + VueUse**（表格/表单/弹窗/抽屉等基座；交互逻辑用 hook）
3. **市面现成方案**（npm / 开源组件库 / 成熟 Vue 3 插件）——已有能力不够时，优先下载接入，禁止从零造轮子
4. **手写**（仅以上都无法满足时）

引入第三方须：适配 Vue 3 + TS、维护活跃、体积与许可可接受，并用本仓库 CSS 变量 / 浅色体系包一层样式，避免视觉割裂。常用类：图表（已有 echarts）、编辑器、上传、虚拟列表、富交互控件等。

需要服务端状态缓存 / 请求去重 / 失效刷新时，可引入 `@tanstack/vue-query`；需要路由 query / params 与响应式双向绑定时，可引入 `@vueuse/router`。按需安装，勿预装未用依赖。

**不存在** `MyTable`、`MyForm`、`MyDialog`、`MyPage`。图标用 `@element-plus/icons-vue`；提示用 `ElMessage` / `ElNotification`。

### 2.2 表单弹窗

有输入的新建/编辑/重命名等：**一律** `el-dialog` + `el-form`，样式走 `src/styles/form.scss`。

- 禁止 `ElMessageBox.prompt`
- `ElMessageBox.confirm` 仅用于无输入确认
- 优先 `label-position="top"`、`align-center`；选填用 `form-label-optional`

### 2.3 放置与抽组件

**共用的抽成组件**，不要复制粘贴同一套 UI/交互：

| 场景 | 位置 |
|------|------|
| ≥2 个页面 / Portal+Admin 共用 | `src/components/` 或 `src/composables/` |
| 仅某一业务模块内共用 | 该模块 `components/`（如 `views/platform/knowledge/components/`） |
| 仅 Admin 内共用 | `modules/admin/components/` |
| 只出现一次、且模板短 | 留在页面内，不必硬拆 |
| 模块私有样式 | 对应目录 `styles/` |

典型应抽：空态/加载块、列表工具栏、分页条、确认删除、上传区、卡片头、筛选条等重复出现的块。逻辑可复用则优先 composable，带固定 UI 则组件。

按独立功能拆分；避免为拆而拆（10 行模板拆成 3 个无意义子组件）。

### 2.4 优先复用（以仓库实存为准）

**Portal / 对话**

| 名称 | 用途 |
|------|------|
| `ConversationAgentPanel` | 左侧/主对话区 |
| `TiptapComposer` | 输入区 |
| `HarnessConfirmationCard` | Agent 二次确认 |
| `AgentMarkdown` / `Agent*Card` / `AgentProcessing*` | 消息与过程展示 |
| `ArtifactPreviewDrawer` + `useArtifactPreview` | 产物预览/下载 |
| `PlatformHeader` / `PlatformSidebar` | Portal 壳 |
| `useConversationWorkspace` | 会话 + SSE + Workbench 串联 |
| `useConversationSSE` | SSE 消费 |
| `WorkbenchPageLayout` 及 `workbench/components/*` | 右侧结果卡片 |

**Admin**

`AdminSidebar`、`AdminHeader`、`AdminListPage`、`AdminPageToolbar`、`AdminPagePagination`，以及各 `Admin*Dialog`。

---

## 3. 数据契约

`src/types/`、`src/api/` 是契约：字段已定义则直接用，不堆 `??` / 多结构猜测 / 字段重命名兼容。

```ts
// ✅
const { data } = await listBatches(sceneCode)
tableData.value = data

// ❌
const list = res?.data?.list ?? res?.data?.items ?? []
```

不符时改类型或对接后端，不用前端兜底掩盖。加载/错误用 `v-loading`、`ElMessage` 即可。

---

## 4. 编码习惯

- 交互逻辑优先 VueUse（`useLocalStorage`、`useDebounceFn`、`useEventListener` 等）；`vue` / `vue-router` / `@vueuse/core` 已自动导入
- 服务端数据需要缓存、重试、失效同步时可用 `@tanstack/vue-query`；路由参数读写可用 `@vueuse/router`（如 `useRouteQuery`）
- 状态：Pinia（`src/stores/`，偏客户端/会话态）；日期：dayjs；路径别名：`@` → `src/`
- 改动最小化；提交前 `pnpm run lint:eslint`，类型 `pnpm run type-check`

---

## 5. 检查清单

1. 布局是否落在「问答 / 左右分栏 / Admin 列表」既有形态内？
2. 是否先复用仓库封装 / Element Plus，不够再引市面组件，而非手写？
3. 重复出现的 UI 是否已抽成共用组件（而非复制粘贴）？
4. 浅色变量是否用对？是否避免暗色壳 / 紫系渐变？第三方样式是否已对齐设计变量？
5. 表单是否 `el-dialog` + `el-form`？
6. API 字段是否按类型直用、无多余兜底？
7. 组件是否放在正确目录？
