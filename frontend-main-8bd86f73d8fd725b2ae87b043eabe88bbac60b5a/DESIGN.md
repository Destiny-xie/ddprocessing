---
version: alpha
name: rong-agent-platform-design
description: |
  荣（RONG）B2B Agent 平台设计系统。参考 VoltAgent/awesome-design-md 中的
  Cal.com（白底、中性、轻阴影 SaaS）骨架 + Coinbase（单一信任蓝品牌电压）。
  全站浅色、清爽、无默认暗色主题；侧栏与内容区同属浅色体系。
  蓝主色 (#2F6BFF) 克制使用；堆叠微阴影 + hairline 边框；Notion 式 pastel
  仅用于 Workbench 功能分区。调性：专业工具，而非营销页或暗色 IDE。

colors:
  primary: "#2F6BFF"
  primary-hover: "#4B84FF"
  primary-active: "#1F56E0"
  primary-light: "#EEF3FF"
  primary-bg: "rgba(47, 107, 255, 0.07)"
  primary-border: "rgba(47, 107, 255, 0.22)"
  on-primary: "#ffffff"

  success: "#10b981"
  success-bg: "#ecfdf5"
  success-border: "#a7f3d0"
  warning: "#f59e0b"
  warning-bg: "#fffbeb"
  warning-border: "#fde68a"
  error: "#ef4444"
  error-bg: "#fef2f2"
  error-border: "#fecaca"
  info: "#3b82f6"
  info-bg: "#eff6ff"
  info-border: "#bfdbfe"

  text-primary: "#101828"
  text-secondary: "#475467"
  text-tertiary: "#98a2b3"
  text-disabled: "#d0d5dd"
  text-inverse: "#ffffff"

  canvas: "#F7F8FA"
  canvas-soft: "#fafafa"
  surface: "#ffffff"
  surface-muted: "#f9fafb"
  surface-subtle: "#f2f4f7"

  border-default: "#E8EAF0"
  border-muted: "#f2f4f7"
  border-strong: "#d0d5dd"

  sidebar-bg: "#ffffff"
  sidebar-bg-elevated: "#F8F9FB"
  sidebar-bg-hover: "#F2F4F7"
  sidebar-bg-active: "rgba(47, 107, 255, 0.08)"
  sidebar-border: "#E8EAF0"
  sidebar-text: "#667085"
  sidebar-text-active: "#101828"
  sidebar-text-muted: "#98a2b3"
  sidebar-icon: "#98a2b3"
  sidebar-icon-active: "#2F6BFF"

  header-bg: "#ffffff"
  header-border: "#EEF0F5"
  header-height: "52px"

  gradient-primary: "linear-gradient(135deg, #2F6BFF 0%, #5B8FFF 100%)"
  gradient-brand: "linear-gradient(135deg, #2F6BFF 0%, #4B84FF 50%, #6BA0FF 100%)"
  gradient-card: "linear-gradient(135deg, #F8FAFF 0%, #F0F5FF 100%)"
  gradient-sidebar: "linear-gradient(180deg, #ffffff 0%, #F8F9FB 100%)"

  pastel-sky: "#e8f4fd"
  pastel-mint: "#e6f7ee"
  pastel-lavender: "#eef1fb"
  pastel-warm: "#fef7ed"
  pastel-rose: "#fdeff2"
  pastel-stone: "#f5f3f0"

  bubble-user-bg: "{colors.primary}"
  bubble-user-text: "#ffffff"
  bubble-ai-bg: "#ffffff"
  bubble-ai-text: "#101828"
  bubble-ai-border: "1px solid {colors.border-default}"

  input-bg: "#ffffff"
  input-border: "#d0d5dd"
  input-border-focus: "#2F6BFF"
  input-shadow-focus: "0 0 0 3px rgba(47, 107, 255, 0.14)"

typography:
  font-sans: "'Inter', 'SF Pro Text', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei UI', sans-serif"
  font-mono: "'JetBrains Mono', 'Fira Code', 'SF Mono', 'Consolas', monospace"
  display-lg:
    fontFamily: "var(--font-sans)"
    fontSize: "28px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.5px"
  heading:
    fontFamily: "var(--font-sans)"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.2px"
  subheading:
    fontFamily: "var(--font-sans)"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.4
  body:
    fontFamily: "var(--font-sans)"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: "var(--font-sans)"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.4
  caption:
    fontFamily: "var(--font-sans)"
    fontSize: "11px"
    fontWeight: 400
    lineHeight: 1.3
  caption-mono:
    fontFamily: "var(--font-mono)"
    fontSize: "11px"
    fontWeight: 400
    lineHeight: 1.3
  button:
    fontFamily: "var(--font-sans)"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: 1.2

rounded:
  sm: "6px"
  md: "8px"
  lg: "12px"
  xl: "16px"
  "2xl": "20px"
  full: "9999px"

spacing:
  xxs: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  xxl: "48px"

shadows:
  level-0: "none"
  level-1: "0 1px 2px rgba(16, 24, 40, 0.04), 0 1px 1px rgba(16, 24, 40, 0.02)"
  level-2: "0 2px 4px rgba(16, 24, 40, 0.04), 0 1px 2px rgba(16, 24, 40, 0.03)"
  level-3: "0 4px 8px -2px rgba(16, 24, 40, 0.06), 0 2px 4px -2px rgba(16, 24, 40, 0.03)"
  level-4: "0 12px 24px -4px rgba(16, 24, 40, 0.08), 0 4px 8px -2px rgba(16, 24, 40, 0.03)"

components:
  sidebar:
    backgroundColor: "{colors.sidebar-bg}"
    textColor: "{colors.sidebar-text}"
    width: "220px"
    widthCollapsed: "64px"
  sidebar-item:
    backgroundColor: "transparent"
    textColor: "{colors.sidebar-text}"
    rounded: "{rounded.md}"
    padding: "{spacing.xs} {spacing.sm}"
  sidebar-item-active:
    backgroundColor: "{colors.sidebar-bg-active}"
    textColor: "{colors.primary}"
    iconColor: "{colors.sidebar-icon-active}"

  header:
    backgroundColor: "{colors.header-bg}"
    borderColor: "{colors.header-border}"
    height: "{colors.header-height}"

  card-panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
    shadow: "{shadows.level-1}"
    border: "1px solid {colors.border-default}"
  card-panel-elevated:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
    shadow: "{shadows.level-2}"
    border: "1px solid {colors.border-default}"

  panel-sky:
    backgroundColor: "{colors.pastel-sky}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
  panel-mint:
    backgroundColor: "{colors.pastel-mint}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
  panel-lavender:
    backgroundColor: "{colors.pastel-lavender}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
  panel-warm:
    backgroundColor: "{colors.pastel-warm}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
  panel-rose:
    backgroundColor: "{colors.pastel-rose}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
  panel-stone:
    backgroundColor: "{colors.pastel-stone}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"

  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: "8px 16px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-primary-active:
    backgroundColor: "{colors.primary-active}"

  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-primary}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    border: "1px solid {colors.border-default}"

  page-header:
    backgroundColor: "{colors.surface}"
    borderColor: "{colors.border-default}"
    padding: "{spacing.md} {spacing.lg}"

  metric-card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.md} {spacing.lg}"
    shadow: "{shadows.level-1}"
    border: "1px solid {colors.border-default}"

  table-row-current:
    backgroundColor: "{colors.primary-light}"

  badge-status:
    rounded: "{rounded.full}"
    padding: "2px 10px"
    typography: "{typography.caption}"

  dialog-overlay:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    shadow: "{shadows.level-4}"

  form-input:
    backgroundColor: "{colors.input-bg}"
    borderColor: "{colors.input-border}"
    rounded: "{rounded.sm}"
  form-input-focus:
    borderColor: "{colors.input-border-focus}"
    shadow: "{colors.input-shadow-focus}"

  chat-bubble-user:
    background: "{colors.primary}"
    textColor: "{colors.bubble-user-text}"
    rounded: "{rounded.lg}"
  chat-bubble-ai:
    backgroundColor: "{colors.bubble-ai-bg}"
    textColor: "{colors.bubble-ai-text}"
    border: "{colors.bubble-ai-border}"
    rounded: "{rounded.lg}"

  step-bar:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.md} {spacing.lg}"

  markdown-body:
    typography: "{typography.body}"
    textColor: "{colors.text-primary}"
    codeBackground: "{colors.surface-subtle}"
    codeFont: "{typography.font-mono}"

transitions:
  fast: "120ms cubic-bezier(0.4, 0, 0.2, 1)"
  base: "200ms cubic-bezier(0.4, 0, 0.2, 1)"
  slow: "300ms cubic-bezier(0.4, 0, 0.2, 1)"

---

## Overview

荣（RONG）是 B2B Agent 平台（Portal 对话 + Admin 后台）。视觉参考
[VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md)：

| 来源 | 取什么 | 不取什么 |
|------|--------|----------|
| **Cal.com** | 白底 canvas、中性灰层级、轻圆角卡片、hairline、Inter 密度 | 黑底 CTA、营销大标题体系 |
| **Coinbase** | 单一信任蓝品牌电压、克制用色 | 全屏深色 hero、加密交易密度 |
| ~~Linear~~ | — | 近黑 canvas、薰衣草紫 accent |
| ~~Intercom~~ | — | 奶油底 + Fin Orange 营销编辑风 |

**关键特征：**
- **全站浅色**：侧栏、顶栏、内容区均为白 / 近白，禁止默认暗色主题
- 信任蓝主色 `{colors.primary}` — CTA、选中态、链接；不用紫系渐变
- 堆叠微阴影 + 1px hairline，卡片「贴在页面上」而非悬浮霓虹
- pastel 仅用于 Workbench 功能分区，不作页面大底
- Element Plus 基座；颜色一律走 `src/styles/variables.scss`

## Colors

### 品牌主色
- **Primary** (`{colors.primary}`): 信任蓝 — 按钮、链接、选中态、聚焦环
- **Primary Hover / Active / Light / BG / Border**: 配套交互与浅底

### 功能色
- **Success / Warning / Error / Info**: 语义色，保持现有绿橙红蓝体系

### 文本层级

| Token | Value | 用途 |
|-------|-------|------|
| `{colors.text-primary}` | #101828 | 标题、正文 |
| `{colors.text-secondary}` | #475467 | 次要说明 |
| `{colors.text-tertiary}` | #98a2b3 | 占位、低优先级 |
| `{colors.text-disabled}` | #d0d5dd | 禁用 |
| `{colors.text-inverse}` | #ffffff | 主色底上的文字 |

### 表面层级

| Token | Value | 用途 |
|-------|-------|------|
| `{colors.canvas}` | #F7F8FA | 页面底色（Cal 式软白灰） |
| `{colors.surface}` | #ffffff | 卡片、面板、弹窗、侧栏 |
| `{colors.surface-muted}` | #f9fafb | 次级背景 |
| `{colors.surface-subtle}` | #f2f4f7 | 代码块、更深内嵌 |

### 边框

| Token | Value | 用途 |
|-------|-------|------|
| `{colors.border-default}` | #E8EAF0 | 默认卡片边框 |
| `{colors.border-muted}` | #f2f4f7 | 极淡分割线 |
| `{colors.border-strong}` | #d0d5dd | 输入框边框 |

### Pastel 面板分区色

仅用于 Workbench 模块底色；文字 / 边框仍用全局 token。

| Token | Value | 典型用途 |
|-------|-------|----------|
| `{colors.pastel-sky}` | #e8f4fd | 数据源、连接 |
| `{colors.pastel-mint}` | #e6f7ee | 清洗、处理 |
| `{colors.pastel-lavender}` | #eef1fb | 图表、可视化 |
| `{colors.pastel-warm}` | #fef7ed | 参数、配置 |
| `{colors.pastel-rose}` | #fdeff2 | 告警、异常 |
| `{colors.pastel-stone}` | #f5f3f0 | 通用 |

### 侧边栏（浅色）

与 Portal `PlatformSidebar` / Admin 侧栏一致：白底 + 右边框。

- **BG** `{colors.sidebar-bg}`: #ffffff
- **Text** `{colors.sidebar-text}` → Active 用 `{colors.primary}` + 浅蓝底
- **Hover** `{colors.sidebar-bg-hover}`: #F2F4F7

### 渐变色

- **Gradient Primary**: 同色相蓝渐变 — 仅必要时（登录装饰、发送钮）；用户气泡优先纯色 `{colors.primary}`
- **禁止** 蓝→紫、紫→靛品牌渐变；禁止深色 hero / 深色 sidebar 渐变作为默认壳

## Typography

- **Sans**: Inter → SF Pro Text → PingFang SC → Hiragino Sans GB → Microsoft YaHei UI
- **Mono**: JetBrains Mono 等（仅代码 / ID / 技术标签）

| Token | Size | Weight | 用途 |
|-------|------|--------|------|
| display-lg | 28px | 600 | 页面大标题 |
| heading | 20px | 600 | 区块 / 弹窗标题 |
| subheading | 16px | 600 | 卡片标题 |
| body | 14px | 400 | 正文 |
| body-sm | 12px | 400 | 辅助 |
| caption | 11px | 400 | 标注 |
| button | 14px | 500 | 按钮 |

## Layout

```
+------+--------------------------------------------------+
| Side |  Header (52px, white, bottom border)              |
| bar  |--------------------------------------------------+
| 220  |  Content (canvas #F7F8FA)                         |
| white|  - 对话 / 列表 / Workbench 卡片                   |
|      |  - 白卡片 + hairline + 微阴影                     |
+------+--------------------------------------------------+
```

产品形态（勿另造骨架）见 `AGENTS.md`：问答 / 左右分栏 / Admin 列表。

## Elevation & Depth

Cal / Vercel 式堆叠微阴影，不用大 blur：

| Level | 用途 |
|-------|------|
| 0 | 全宽区、表格 |
| 1 | 默认卡片 |
| 2 | hover / 悬浮卡片 |
| 3 | 下拉 |
| 4 | 弹窗、抽屉 |

配合 1px `{colors.border-default}`，边缘始终清晰。

## Shapes

- 默认卡片 / 按钮：`{rounded.md}` 8px
- 弹窗 / 大气泡：`{rounded.lg}` 12px
- 徽章：`{rounded.full}`
- 不做默认 pill 主按钮

## Components

**Sidebar** — 浅色导航（Portal / Admin）。选中：主色字 + `{colors.sidebar-bg-active}`。

**Header** — 白底 52px，底部分割线。

**Card / Metric** — 白底、微阴影、hairline。

**Button Primary** — 实心信任蓝，非紫渐变。

**Chat Bubble** — 用户：实心主色白字；AI：白底边框。

**Form** — `el-dialog` + `el-form`（`form.scss`）；禁止 `ElMessageBox.prompt`。

## Do's and Don'ts

### Do
- 颜色只用 CSS 变量（`variables.scss`）
- 全站浅色壳；侧栏与内容同属浅色体系
- pastel 只做 Workbench 分区
- 复用仓库组件 / Element Plus / VueUse

### Don't
- 不要默认暗色主题、深色侧栏壳、近黑 Linear canvas
- 不要蓝紫 / 紫靛品牌渐变、霓虹 glow、过度圆角 pill 堆砌
- 不要奶油底 + terracotta / 编辑风 Intercom 套到工具台
- 不要硬编码色值；不要 `ElMessageBox.prompt` 收集输入

## Responsive Behavior

| Name | Width |
|------|-------|
| sm | 640px |
| md | 768px |
| lg | 1024px |
| xl | 1280px |

- < 1024px 侧栏可收至 64px
- < 768px 卡片单列；表格横向滚动

## Iteration Guide

1. 先读本文件 + `AGENTS.md`，再改 UI
2. 页面级改版进度见 [`DESIGN-MIGRATION.md`](./DESIGN-MIGRATION.md)
3. 改色只动 `src/styles/variables.scss` 与 `element-theme.scss`，保持同步
4. 新 pastel ≤ 8 种
5. 提交前：`pnpm run lint:eslint`、`pnpm run type-check`

## Known Gaps

- 过渡时间未在所有组件统一
- 暗色模式不在范围内
- 移动端细节待补
- 打印样式未定义

## Source References

- [Cal.com DESIGN.md](https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/cal)
- [Coinbase DESIGN.md](https://github.com/VoltAgent/awesome-design-md/tree/main/design-md/coinbase)
- Collection: [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md)
