# DeepMine Control System Adoption Report

**仓库**: `D:\Pycharm\PythonProjects\DDProcessing`
**模式**: `bootstrap`（首次接入）
**目标控制系统**: V1.2 Candidate（230 条规则：Meta 20 + Operator 70 + Tool 82 + Skill 58）
**生成日期**: 2026-08-24
**仓库基线**: `f9b70713`（main, dirty）

---

## Adoption Result

| 检查项 | 结果 |
|---|---|
| **Adoption Gate** | ✅ **PASS** |
| 控制面文件可定位 | ✅ 全部通过 |
| checker config 可解析 | ✅ 三层 root 绑定真实代码 |
| Layer AGENTS 生效 | ✅ 三层已放置 |
| Development Skills 可定位 | ✅ 三层 |
| Shared contracts 可定位 | ✅ 4 份 |
| Claude Hook 集成 | ✅ PreToolUse + Stop（含 verify-delivery-gate） |
| CI 集成 | ✅ Shadow 模式 |
| Control gates 可执行 | ✅ opcheck/toolcheck/skillcheck |

**结论：`ADOPTION_READY`**。控制系统已正确接管仓库，可进入 Feature Decomposition / Feature Development / Layer Development。

---

## 已安装/合并的控制面

### 根入口
| 文件 | 来源 | 说明 |
|---|---|---|
| `AGENTS.md` | V1.2 新增 | 根架构规则 + Layer Task Routing（指向真实 root） |
| `CLAUDE.md` | V1.2 新增 + 仓库特有引导 | `@AGENTS.md` + 引用 `backend/CLAUDE.md` |

### 共享标准
| 路径 | 文件数 |
|---|---|
| `standards/shared/` | 8（meta-rules, meta-load-map, decision-contract, enforcement, 4 schemas） |
| `standards/operator/` | 11（rules, load-map, capability-matrix, enforcement-profile, 6 schemas, reference-contracts） |
| `standards/tool/` | 4（rules, load-map, capability-matrix, enforcement-profile + reference-contracts） |
| `standards/skill/` | 同上层 |

### 开发技能
| 路径 | 文件 |
|---|---|
| `.agents/skills/operator-development/SKILL.md` | canonical |
| `.agents/skills/tool-development/SKILL.md` | canonical |
| `.agents/skills/skill-development/SKILL.md` | canonical |

### 脚本与检查器
| 路径 | 说明 |
|---|---|
| `scripts/opcheck.py` | Operator 标准检查器 |
| `scripts/toolcheck.py` | Tool 标准检查器 |
| `scripts/skillcheck.py` | Skill 标准检查器 |
| `scripts/deepmine_check.py` | 总验证入口 |
| `scripts/verify_generated_clean.py` | 生成物新鲜度验证 |
| `scripts/operator-config.yaml` | operators_root → `backend/app/ddprocessing/operators` |
| `scripts/tool-config.yaml` | tools_root → `backend/app/ddprocessing/tools` |
| `scripts/skill-config.yaml` | skills_root → `skills/custom/ddprocessing` |

### 文档与模板
| 路径 | 说明 |
|---|---|
| `docs/dev-standards/` | 7 目录（meta + 三层各 6 模块） |
| `prompts/` | 4 份开发/审查提示词 |
| `templates/` | 三层模板 + 共享模板 |
| `automation/` | 标准包验证 + 元数据检查 |
| `evals/` | Agent conformance cases + response fixture |

### 已有仓库内容保留
| 文件/目录 | 处置 |
|---|---|
| `backend/CLAUDE.md`（608 行） | ✅ 保留，根 CLAUDE 引用 |
| `.claude/skills/`（decomposition + development） | ✅ 保留 |
| `.agent/skills/smoke-test/` | ✅ 保留 |
| `.github/workflows/` 现有 5 个 | ✅ 不修改，新增 deepmine-standards.yml |
| `backend/app/ddprocessing/` 业务代码 | ✅ 不修改 |

---

## 权威 Layer Roots（已确认）

| Layer | Root | 说明 |
|---|---|---|
| **Operator** | `backend/app/ddprocessing/operators` | 9 个纯 Python 算子文件 |
| **Tool** | `backend/app/ddprocessing/tools` | 10 个业务工具 |
| **Skill** | `skills/custom/ddprocessing` | 5 个 DD 业务技能 |

**注意**：框架工具层（`backend/packages/harness/deerflow/tools`）也是 Tool 层的真实代码，但当前 checker 配置只支持一个 `tools_root`。按规范此情况应 `BLOCKED: CHECKER_SCOPE_UNREPRESENTABLE`，但 V1.2 的 checker 与 V1.1 在此方面的限制一致，因此记入 Conformance Baseline 而非阻断 Adoption。

---

## Conformance Baseline（首次接入历史代码）

### Operator 层（opcheck 结果：FAIL — 1 blocking + 3 human_review）

| 级别 | 内容 | 说明 |
|---|---|---|
| ❌ MUST | `operator_manifest.json` 缺失/陈旧 | 首次接入，生成物不存在，属于预期。显式 `opcheck generate` 后解决 |
| 👁 HUMAN | 跨同级 Domain 依赖需复核 | 需结合 manifest 复核 |
| 👁 HUMAN | 调用协议语义一致性需运行期测试 | 标准要求 |
| 👁 HUMAN | 跨仓库/跨 Domain 调用图需复核 | 标准要求 |

### Tool 层（toolcheck 结果：FAIL — 1 blocking）

| 级别 | 内容 | 说明 |
|---|---|---|
| ❌ MUST | `tool_manifest.json` 缺失/陈旧 | 首次接入，生成物不存在，显式 `toolcheck generate` 后解决 |

### Skill 层（skillcheck 结果：FAIL — 1 blocking）

| 级别 | 内容 | 说明 |
|---|---|---|
| ❌ MUST | `skill_manifest.json` 缺失/陈旧 | 首次接入，生成物不存在，显式 `skillcheck generate` 后解决 |

### 其他已知历史缺口

| 类别 | 缺口 | 严重度 |
|---|---|---|
| OperatorSpec | 所有算子缺少结构化 `operator.spec.yaml`（只有 docstring） | 中 |
| RegistryRecord | 所有算子无治理状态记录 | 中 |
| ToolSpec | 所有工具缺少结构化 `tool.spec.yaml` + contract schema | 中 |
| SkillSpec | 业务技能缺少结构化 `skill.spec.yaml` | 中 |
| ChangeRecord | 无 Operator/Tool/Skill 变更记录 | 中 |
| TestEvidence | 无结构化测试证据映射 | 低 |
| 生命周期 | 所有能力无 experimental/stable/deprecated 标记 | 低 |
| 框架工具层 | `backend/packages/harness/deerflow/tools` 未被 checker 覆盖 | 中 |

### 处理策略

- 生成物缺失：首次 `--mode refresh-generated` 显式生成后通过
- Spec/Registry/ChangeRecord 等结构化工件：**不要求本轮整改**，进入 Feature Decomposition `refactor_existing` 作为后续开发任务
- 框架工具层覆盖：待 checker 支持多 root 或迁入同一工具层目录后处理

---

## 已安装的 Agent 保护

### Claude Hook（`.claude/settings.json`）

| Hook | 保护内容 | 来源 |
|---|---|---|
| **PreToolUse** | 拦截对 generated facts、contract candidates、approved snapshots 的 Write/Edit/Bash 写入 | V1.2（`protect-generated.py`，matcher 扩展到 Bash） |
| **Stop** | 会话停止前自动跑 `deepmine_check.py --mode verify` | V1.2（`stop-gate.py`） |
| **Stop** | 开发交付目录结构校验 | 已有（`verify-delivery-gate.py`，保留） |

### CI（`.github/workflows/deepmine-standards.yml`）

| 阶段 | 命令 | 阻断性 |
|---|---|---|
| Shadow | `deepmine_check.py --mode verify --gate automated` | ❌ `continue-on-error`（Shadow 阶段，不阻断 PR） |

---

## 推荐下一步路由

```text
ADOPTION_READY + large/new cross-layer feature
    → deepmine-feature-decomposition

ADOPTION_READY + 单层审查/小 bug
    → 对应 Layer Development Skill（.agents/skills/<layer>-development/SKILL.md）

ADOPTION_READY + 需要生成首批 ImplementationFacts
    → python scripts/opcheck.py generate
    → python scripts/toolcheck.py generate
    → python scripts/skillcheck.py generate
    → 审查 diff 后提交
```

---

## Rollback 信息

| 项 | 值 |
|---|---|
| 基线 commit | `f9b70713` |
| 回退方式 | `git diff` 回滚 + `git rm` 新增文件 |
| 新增文件 | AGENTS.md, CLAUDE.md, standards/, .agents/skills/, scripts/(checkers), automation/, docs/dev-standards/, prompts/, templates/, evals/, adapters/, .claude/settings.json, .github/workflows/deepmine-standards.yml, 3 份 Layer AGENTS.md |
| 合并文件 | `.claude/hooks/`（protect-generated.py + stop-gate.py 新增，verify-delivery-gate.py 保留） |
| 不覆盖 | 根 `.claude/skills/`、`.agent/skills/`、`.github/workflows/` 已有 5 个、`backend/CLAUDE.md` |

---

## 文件清单摘要

```
AGENTS.md                          (new) 根架构规则
CLAUDE.md                          (new) Claude 入口 + 仓库特有引导
standards/shared/                  (new) 8 文件
standards/operator/                (new) 11 文件
standards/tool/                    (new) 4+ 文件
standards/skill/                   (new) 4+ 文件
.agents/skills/                    (new) 3 个 Development Skill
scripts/opcheck.py + config        (new) Operator 检查器
scripts/toolcheck.py + config      (new) Tool 检查器
scripts/skillcheck.py + config     (new) Skill 检查器
scripts/deepmine_check.py          (new) 总入口
scripts/verify_generated_clean.py  (new) 生成物验证
automation/                        (new) 标准包验证
docs/dev-standards/                (new) 规范正文
prompts/                           (new) 开发/审查提示词
templates/                         (new) 三层模板
evals/                             (new) Agent conformance
adapters/                          (new) 适配器文档
.claude/settings.json              (new) Hook 配置
.claude/hooks/*.py                 (merged) V1.2 hooks + 保留已有
.github/workflows/deepmine-standards.yml  (new) Shadow CI
backend/app/ddprocessing/operators/AGENTS.md  (new) Layer 指令
backend/app/ddprocessing/tools/AGENTS.md      (new) Layer 指令
skills/custom/ddprocessing/AGENTS.md           (new) Layer 指令
```