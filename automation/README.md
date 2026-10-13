# DeepMine Automation Responsibilities

本目录负责标准包自身的 Schema、Rule index、load-map、adapter、eval、发布清单与跨文件一致性。层级源码和生成事实由 `scripts/opcheck.py`、`scripts/toolcheck.py`、`scripts/skillcheck.py` 检查。

| 检查器 | 机器责任 | 不替代的责任 |
|---|---|---|
| `validate_standard_package.py` | 规则与 canonical section 对齐、Schema、Meta/Layer load-map 全覆盖、adapter 薄封装、ChangeRecord、eval 资产、release manifest | 业务语义、科学正确性、公共化审批 |
| `opcheck.py check` | Operator 边界、契约、依赖、能力测试、快照，以及 Manifest/contract candidate/ImplementationFacts 当前性 | 跨 Domain 语义、最终兼容批准、科学结论 |
| `toolcheck.py check` | Tool Core/Adapter 边界、契约、生成事实、能力测试证据 | 真实 Runtime 的权限、副作用、重试、确认、恢复行为 |
| `skillcheck.py check` | Skill 边界、资源引用、脚本约束、生成事实、场景证据 | 真实 Agent 路由效果与业务验收 |
| `scenario_check.py` | Runtime Reference Contract fixture 的 Schema、覆盖和差异化断言 | Runtime integration test 的实际执行 |
| `conformance_eval.py` | case/response 合同与 scorer；fixture 只验证 harness | Codex/Claude 的真实 trajectory 合规性 |
| `verify_generated_clean.py` | 当前状态先检查；临时副本连续两次重生成并做字节级比较 | 人工确认生成差异的业务合理性 |

## 标准执行顺序

`check current state -> necessary explicit generate -> review diff -> check again -> tests -> human review/approval`

CI 不得执行 generate。发布时先运行 `automation/update_file_manifest.py`，再运行带 `--release` 的验证。
