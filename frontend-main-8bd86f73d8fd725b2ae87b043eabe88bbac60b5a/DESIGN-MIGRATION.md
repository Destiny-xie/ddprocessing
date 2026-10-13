# 设计改版清单（清爽浅色）

> 目标风格见根目录 [`DESIGN.md`](./DESIGN.md)：Cal.com 白底中性 + Coinbase 信任蓝 `#2F6BFF`。  
> **禁止**：默认暗色壳、蓝紫品牌渐变、硬编码旧紫 `#4f6ef7`。  
> 颜色一律走 `src/styles/variables.scss`。  
> **范围**：色值 token **+** 不合理的密度 / 留白 / 双层标题 / 分栏比例；不另造产品骨架。

## 进度图例

| 标记 | 含义 |
|------|------|
| ✅ | 已对齐新 token / 已改版 |
| 🔧 | 进行中 / 本轮优先 |
| ⬜ | 待改 |
| — | 基本已用变量，低优先级巡检 |

---

## 0. 设计系统（基座）

| 项 | 路径 | 状态 | 说明 |
|----|------|------|------|
| 设计文档 | `DESIGN.md` | ✅ | 已切 Cal + Coinbase |
| CSS 变量 | `src/styles/variables.scss` | ✅ | 主色 / 浅色侧栏 / 去紫渐变 |
| Element 主题 | `src/styles/element-theme.scss` | ✅ | primary base |
| 全局微调 | `src/styles/index.scss` / `form.scss` | — | 选区色已跟主色；表单巡检 |
| Agent 约定 | `AGENTS.md` | ✅ | 视觉基调已更新 |

---

## 1. 登录 / 认证（P0 · 必改）

| 页面 | 路径 | 状态 | 改什么 |
|------|------|------|--------|
| Portal 登录 | `src/views/auth/LoginView.vue` | ✅ | **左侧品牌区冻结不动**；右侧表单已跟主色 token（实心主色按钮） |
| Admin 登录 | `src/modules/admin/views/AdminLoginView.vue` | ✅ | 左侧满幅渐变 → 浅色信任蓝面板；按钮实心主色 |

---

## 2. Portal 壳与对话（P0）

| 页面 / 组件 | 路径 | 状态 | 改什么 |
|-------------|------|------|--------|
| 平台布局 | `src/layouts/PlatformLayout.vue` | — | 确认 canvas / 侧栏白底 |
| 侧栏 | `src/components/PlatformSidebar.vue` | ✅ | 已浅色；分隔线渐变中性 |
| 顶栏 | `src/components/PlatformHeader.vue` | ✅ | 头像实心主色 + `--text-inverse` |
| 模块壳 | `src/components/PortalModuleShell.vue` | ✅ | 头像色用变量 |
| 对话首页 | `src/views/platform/ConversationHomeView.vue` | ✅ | 落地页去叠卡片；分栏顶栏收成工具条；空态去虚线框 |
| 引导空态 | `src/views/platform/components/ConversationHomeOnboarding.vue` | ✅ | step marker 实心主色；surface 底 |
| 对话面板 | `src/components/ConversationAgentPanel.vue` | ✅ | 推荐点实心主色（其余巡检） |
| 输入区 | `src/components/TiptapComposer.vue` | ✅ | 发送钮实心主色 |
| 确认卡 | `src/components/HarnessConfirmationCard.vue` | — | 警告渐变可留，色用变量 |
| 历史抽屉 | `src/views/platform/components/WorkbenchHistoryDrawer.vue` | ✅ | 空态虚线框；hover 主色边 |
| 文件抽屉 | `src/views/platform/components/ConversationFileDrawer.vue` | ✅ | 同上；列表项卡片化 |
| 新建项目 | `src/views/platform/components/ProjectCreateDialog.vue` | — | 走 form.scss |

---

## 3. Workbench 结果区（P1）

| 页面 / 组件 | 路径 | 状态 | 改什么 |
|-------------|------|------|--------|
| 页布局 | `.../WorkbenchPageLayout.vue` | ✅ | 完成态 success token；侧栏密度：标题 18px、间距收紧 |
| 步骤条 / 项 | `WorkbenchStepBar/Item/Connector.vue` | ✅ | 状态色统一；步骤条 padding 收紧 |
| 指标卡 | `WorkbenchMetricCard.vue` | ✅ | theme → CSS 变量；补边框（DESIGN metric-card） |
| 图表 | `WorkbenchLineChart/ScatterChart.vue` | ✅ | series 默认色跟 `--color-primary` |
| 区块 / 表格 / 地图等 | `WorkbenchBlock*` / `StatsTable` / `ResultMap` 等 | — | 巡检硬编码 |
| Demo | `workbench/demo/*` / `WorkbenchDemoView.vue` | ✅ | mock 系列色跟新主色 |

---

## 4. 知识库（P1）

| 页面 | 路径 | 状态 | 改什么 |
|------|------|------|--------|
| 布局 | `src/layouts/KnowledgeLayout.vue` | — | 壳层 |
| 管理 | `KnowledgeManageView.vue` | ✅ | 四栏比例收紧；≤1024 隐藏目录栏让文档主区 |
| 全局库 | `KnowledgeGlobalView.vue` | ✅ | 文件类型色走语义 token；docx→primary |
| QA | `KnowledgeQaView.vue` + `KnowledgeQaPanel.vue` | ✅ | 空态虚线框 + 主色图标 |
| 面板族 | `KnowledgeLibrary/Document/Folder/Detail/Create*` | ✅ | 头栏压缩；副标题隐藏；空态统一 |

---

## 5. 记忆 Memory（P1）

| 页面 | 路径 | 状态 | 改什么 |
|------|------|------|--------|
| 布局 | `src/layouts/MemoryLayout.vue` | — | |
| 全局 / 项目 | `MemoryGlobalView.vue` / `MemoryProjectView.vue` | ✅ | 项目空态虚线框 |
| 编辑器 / 修订 | `MemoryEditor.vue` / `MemoryRevisionDrawer.vue` | ✅ | 修订抽屉空态对齐 |

---

## 6. 成果中心（P1）

| 页面 | 路径 | 状态 | 改什么 |
|------|------|------|--------|
| 成果中心 | `ArtifactCenterView.vue` | ✅ | 列表栏收窄；元信息两列；空态文案修正 |

---

## 7. Admin 后台（P2）

| 页面 | 路径 | 状态 | 改什么 |
|------|------|------|--------|
| Admin 主题 | `modules/admin/styles/theme.scss` | ✅ | 全量跟全局浅色 token；侧栏宽 220 |
| 侧栏 / 顶栏 | `AdminSidebar.vue` / `AdminHeader.vue` | ✅ | 密度收紧；头像实心主色 |
| Dashboard | `AdminDashboardView.vue` | ✅ | hero/模块卡密度；空态虚线框 |
| 用户 / 角色 / Agent / 知识 / 审计 / 设置 | 各 `Admin*View.vue` | ✅ | `shared.scss` 统一列表密度与空态 |
| 知识库治理指标 | `AdminKnowledgeView.vue` | ✅ | 指标卡收紧；首卡主色强调 |
| 各类 Dialog | `Admin*Dialog.vue` | — | 已走 form；确认主色按钮 |

---

## 8. 改版原则（执行时）

1. **先 token，再结构**：色能解决的不改结构；结构不合理时允许调密度 / 去重复标题 / 收分栏。  
2. **登录与壳优先**：用户第一眼是登录 + 侧栏 + 对话。  
3. **实心主色 > 渐变**：按钮 / 用户气泡 / step marker 优先 `var(--color-primary)`。  
4. **语义色可硬编码例外**：文件类型（pdf 红 / img 紫）可保留，但不进品牌渐变。  
5. **不另造布局骨架**：仍落在「问答 / 左右分栏 / Admin 列表」三种形态。  
6. **做完勾选本表**：改一页勾一页，避免漏网。

---

## 9. 建议实施顺序

```
P0  登录 ×2 → Platform 壳 → Conversation + Composer
P1  Workbench → 知识库 → Memory → 成果中心
P2  Admin 列表与 Dashboard 统一抛光
```

---

## 10. 验收清单

- [x] 无 `#030a18` / 深色全屏壳（Portal 登录左侧品牌区按约定保留）
- [x] 无蓝→紫品牌渐变作为默认 CTA
- [x] 主交互色目测为 `#2F6BFF` 系
- [x] Portal / Admin 侧栏均为浅色
- [x] `pnpm run lint:eslint` 通过
