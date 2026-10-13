# Operator 标准模块索引

本目录保存 Operator 开发标准的规范性正文。Agent 不应全量加载；先执行 Skill，再依据当前阶段和触发条件读取规则 ID 对应章节。

## 模块

| 文件 | 读取条件 |
|---|---|
| `00-core-governance.md` | 公共 Operator 新增、治理变更、标准解释 |
| `10-boundary-dependency-api.md` | 任何新增、重构、分层或依赖变更 |
| `20-contract-error-diagnostics.md` | 任何公共契约或实现变更 |
| `30-state-runtime-randomness.md` | stateful、模型、随机、GPU、多后端、流式或资源密集场景 |
| `40-discovery-version-lifecycle.md` | 新增、兼容性、版本、manifest、快照或生命周期变更 |
| `50-testing-scientific-validation.md` | 测试设计、stable 准入、领域算法和性能验证 |
| `60-ci-acceptance.md` | 审查、CI、合并和验收 |

具体映射见 `standards/operator/load-map.yaml`。同一任务涉及多个模块时也应按阶段读取，不在任务开始时一次性加载。

## 规则标识

规则使用 `OP-<GROUP>-NNN`：

- `GOV`：治理与事实来源；
- `BND`：边界；
- `DEP`、`API`：依赖与公共 API；
- `CTR`、`ERR`：契约与错误；
- `STA`、`RUN`、`RNG`：状态和运行；
- `DIS`、`MAN`、`VER`、`LFC`、`CHG`：发现、版本和治理；
- `TST`、`SCI`、`CI`：测试、科学验证和验收。

`standards/operator/rules.yaml` 只记录规则元数据和正文位置，正文以本目录对应规则章节为准。

## 标准架构

下图说明常驻指令、任务流程、按需标准和机器治理之间的关系。

```mermaid
flowchart LR
    root_rules["根 AGENTS.md<br/>常驻硬边界"] --> path_rules["Operator AGENTS.md<br/>目录约束"]
    path_rules --> skill_flow["Operator Skill<br/>阶段路由"]
    skill_flow --> load_map{"任务条件"}
    load_map --> standard_module["按需标准模块<br/>规范性正文"]
    standard_module --> templates["Spec / Registry / ChangeRecord"]
    templates --> generated["manifest / snapshot<br/>自动生成"]
    standard_module --> checks["静态检查 / 测试 / 人工审查"]
    generated --> checks
```

文本说明：Agent 先接受小型常驻约束，再由 Skill 根据任务条件读取规则；结构化事实生成 manifest 和快照，最后由机器检查与人工审查共同验收。
