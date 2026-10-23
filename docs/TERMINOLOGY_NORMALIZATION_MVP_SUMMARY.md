# 地质术语规范化 MVP 工作总结

> 日期：2026-10-09  
> 当前状态：功能实现及自动测试已通过；公共 Operator/Tool 尚待人工审批  
> 适用数据：数据接入后生成的 `geology_interval` 主数据集

## 1. 背景与目标

地质定名审查模块的初衷，是减少不同记录人员描述同一地质现象时产生的用词差异，避免这些差异影响后续统计和分析。

由于暂时无法获得正式、完整的地质专业术语规范，本阶段没有构建行业标准术语库，而是基于项目当前已有的四类词典和现有分层数据，实现一个最基本、可运行、可审核、可回退的术语规范化 MVP。

本次工作的核心目标是：

> 对 `geology_interval` 中的 `rock_name` 和 `description` 做确定性的术语替换，但不覆盖原始文本，不进行地质语义推断，所有修改必须经过“预览—用户确认—应用”流程。

本阶段没有引入 LLM、Embedding、机器学习模型或词典外术语召回。

## 2. MVP 能力范围

### 2.1 当前支持

- 使用项目已有四类词典：
  - `lithology`：岩性；
  - `alteration`：蚀变；
  - `mineral`：矿物；
  - `structure`：构造。
- 规范化以下字段：
  - `rock_name`；
  - `description`。
- 应用后**就地更新** `rock_name` / `description` 标准字段并写入新的不可变表 revision（rN+1）；
- 原始内容完整保留在上一 revision；**不新增** `normalized_*` 平行列。
- 记录每次替换对应的：
  - `row_id`；
  - 字段名（`field_changes.before/after`）；
  - 词典领域；
  - 原术语；
  - 目标术语；
  - 起止字符位置。
- 支持预览、确认、应用、新版本保存、防重复执行、过期预览检测和审计记录。

### 2.2 当前不支持

- 不发现词典外术语。
- 不推荐新的规范词。
- 不自动扩充或批准词典。
- 不判断否定、程度、范围等语义。
- 不从描述中抽取地质事件。
- 不判断映射在专业地质语义上是否正确。
- 不使用 LLM 或向量模型。
- 不把当前项目词典声明为行业标准。
- 不同步覆盖初始六表目录中的 `tables/geology_interval.csv`。

## 3. 分层架构

本次实现遵循仓库的 `operator -> tool -> skill -> workflow -> agent` 能力分层，新增了 Operator、Tool 和 Skill 三层能力。

```text
Agent
  ↓
terminology-normalization Skill
  ↓
run_terminology_normalization Tool
  ↓
terminology_normalization Operator
  ↓
现有四类词典 + geology_interval 数据
```

### 3.1 Operator 层

实现位置：

```text
backend/app/ddprocessing/operators/terminology_normalization/
```

Operator 负责纯计算：

- 词典合法性检查；
- 保守的文本形式归一化；
- 术语匹配；
- 重叠命中消解；
- 替换结果计算；
- 替换证据生成；
- 源数据、词典及规范化结果指纹计算。

Operator 不读取文件、不保存结果、不访问 Agent State，也不依赖 Tool、Skill、Workflow 或 Agent。

层级决策为 `new_operator`。现有 `text_features.py` 主要负责分词、差集和特征提取，不具备安全、可审计的术语替换契约，因此没有直接复用其替换逻辑。

### 3.2 Tool 层

实现位置：

```text
backend/app/ddprocessing/tools/terminology_normalization/
```

新增 Tool：

```text
run_terminology_normalization
```

支持两个动作：

```python
action="preview"
action="apply"
```

Tool 负责：

- 解析当前 `dataset_id`；
- 加载版本化数据集；
- 加载四类词典；
- 调用术语规范化 Operator；
- 生成并保存审查记录；
- 创建一次性确认单；
- 校验确认单、数据指纹和审查内容；
- 保存不可变数据集新版本；
- 更新 Agent State 中的轻量引用。

层级决策为 `new_tool`。原有 `run_lexicon_management` 同时承担扫描、关键词提取和直接替换，且使用旧字段名、顺序替换和覆盖式写入，不符合本次审查、确认和审计要求。

### 3.3 Skill 层

实现位置：

```text
skills/custom/ddprocessing/terminology-normalization/
```

Skill 适用于以下用户请求：

- “做一下地质定名审查”；
- “统一岩性名称”；
- “规范描述中的地质术语”；
- “检查地质描述用词是否一致”。

Skill 明确要求 Agent：

1. 必须先调用 `preview`；
2. 必须说明当前词典只是项目临时词典；
3. 必须展示命中统计和代表性差异；
4. 用户未明确确认时不得调用 `apply`；
5. 不得把文字规范化结果解释成地质分析结论。

层级决策为 `new_skill`。该任务是一个可复用的短程交互方法，不需要 Workflow 的持久等待、补偿和跨阶段恢复能力。

## 4. 术语匹配算法

### 4.1 保守的形式归一化

文本进入匹配前会进行有限的 Unicode 兼容归一化：

- 统一兼容字符中的字母和数字；
- 去除零宽空格；
- 将不间断空格转换为普通空格；
- 保留中文标点；
- 保留数学符号；
- 不对整段文本做排版改写。

初版曾使用整段 NFKC 归一化，真实数据试运行时发现会将中文逗号、全角比较符号等一起改写，产生大量与术语无关的变化。当前实现已改为只归一化字母和数字，真实数据中的纯格式变化为 `0`。

### 4.2 词典预检查

所有词典参与匹配前先执行一致性检查。以下情况会直接阻止执行：

- 原术语为空；
- 目标术语为空；
- 同一原术语映射到多个不同目标；
- 存在非幂等映射链。

例如：

```text
A → B
B → C
```

该映射会造成同一文本重复运行后结果继续变化，因此 MVP 采用 fail-closed 策略，要求先修正词典。

### 4.3 最长词优先

多个词条重叠命中时采用：

```text
从左到右 + 同位置最长词优先
```

例如词典同时存在：

```text
破碎 → 碎裂
破碎带 → 碎裂岩带
```

原文中的“破碎带”会整体替换为“碎裂岩带”，不会先处理较短的“破碎”。

### 4.4 已规范词保护

当前词典存在：

```text
黄铁 → 黄铁矿
```

如果文本已经是“黄铁矿”或“黄铁矿化”，算法会识别当前位置已经包含更长的目标术语，不再替换其中的“黄铁”，从而避免：

```text
黄铁矿 → 黄铁矿矿
黄铁矿化 → 黄铁矿矿化
```

单独出现的“黄铁”仍会规范为“黄铁矿”。

### 4.5 确定性与可复现性

算法只执行一次确定性替换，不对输出递归匹配。相同文本和相同词典一定产生相同结果。

每次替换都会输出原文本中的字符位置和词典领域，供前端展示、人工审查和问题追踪。

## 5. 预览、确认和应用流程

完整执行流程如下：

```text
用户提出定名审查
  ↓
run_terminology_normalization(action="preview")
  ↓
加载当前数据和四类词典
  ↓
执行术语匹配并生成逐项差异
  ↓
保存 TerminologyReview
  ↓
生成一次性 confirmation_id
  ↓
向用户展示摘要和代表性差异
  ↓
等待用户明确确认
  ↓
run_terminology_normalization(
    action="apply",
    confirmation_id="..."
)
  ↓
重新校验数据和确认绑定
  ↓
就地更新 rock_name / description 标准字段（field_changes.before/after 记录审计）
  ↓
保存新的不可变表 revision（rN+1）
```

### 5.1 Preview 阶段

预览返回：

- `review_id`；
- `confirmation_id`；
- 数据总行数；
- 受影响行数；
- 替换次数；
- 按领域统计；
- 按映射规则统计；
- 最多 20 条逐行差异样例；
- 规范化结果指纹；
- 当前 MVP 的限制说明。

预览不会创建新数据版本。

如果没有任何变化，则返回：

```json
{
  "status": "no_changes"
}
```

无变化时不创建确认单，也不生成新版本。

### 5.2 Apply 阶段

应用前会重新检查：

- `confirmation_id` 是否存在；
- 是否过期；
- 是否已经使用；
- 是否属于当前数据集；
- 是否绑定当前 `review_id`；
- 源数据指纹是否一致；
- 词典指纹是否一致；
- 规范化结果指纹是否一致；
- 当前行集合是否与预览时一致；
- `row_id` 是否仍然非空且唯一。

如果预览后数据发生变化，旧确认单不会继续执行，而是要求重新预览。

确认单是一次性的。同一个 `confirmation_id` 再次调用 `apply` 会返回 `blocked`，不会生成重复版本。

## 6. 输出数据设计

应用后**就地更新**标准字段并写入新的不可变表 revision（rN+1）：

```text
rock_name     → 就地替换为规范化建议值
description   → 就地替换为规范化建议值
```

**不新增** `normalized_*` 平行列。原始内容完整保留在上一 revision。

示例（r1 → r2）：

| rock_name (r1) | rock_name (r2) |
|---|---|
| 破碎带 | 碎裂岩带 |
| 砂岩 | 砂岩 |

| description (r1) | description (r2) |
|---|---|
| 见黄铁 | 见黄铁矿 |

该设计使下游能够：
- 直接读取最新 revision 的标准字段，无需判断应使用原字段还是 normalized_*；
- 每次 revision 都是自洽的数据快照，可单独读取、验证和回退；
- 通过审查记录（`field_changes.before/after`）对照原文审查替换结果。

## 7. 审查记录与数据指纹

审查 Schema：

```text
backend/app/ddprocessing/schemas/terminology.py
```

审查记录 Repository：

```text
backend/app/ddprocessing/repositories/terminology_review_repository.py
```

默认保存目录：

```text
.deer-flow/ddprocessing/results/terminology_reviews/
```

每条审查记录包含：

- `review_id`；
- `dataset_id`；
- 源数据版本；
- 参与的词典领域；
- 参与规范化的字段；
- 源数据指纹；
- 词典指纹；
- 规范化结果指纹；
- 统计摘要；
- 逐行规范化结果；
- 逐项替换证据；
- 审查状态；
- 应用后的数据版本。

三类指纹分别用于：

| 指纹 | 作用 |
|---|---|
| 源数据指纹 | 检测预览后原数据是否变化 |
| 词典指纹 | 标记预览所使用的准确词典版本 |
| 规范化结果指纹 | 绑定确认单与待写入的规范化结果 |

## 8. Agent State 设计

在 `DDProcessingState` 中新增：

```python
terminology_review_id
terminology_review_status
terminology_review_summary
```

状态只保存引用和摘要，不保存逐行大对象。完整审查结果通过 `review_id` 从 Repository 加载。

可能的状态包括：

```text
ready
no_changes
applied
applied_with_audit_warning
blocked
failed
```

## 9. 失败处理

### 9.1 新数据版本写入失败

如果确认单已经消费，但数据版本写入失败：

- 返回 `failed`；
- 明确说明确认单已经消费；
- 要求检查存储后重新生成预览；
- 不允许直接重放旧确认单，避免重复版本。

### 9.2 数据写入成功但审计状态更新失败

如果新数据版本已经成功保存，但审查记录状态更新失败，则返回：

```text
applied_with_audit_warning
```

此状态明确表示：

- 数据版本已经生成；
- 版本号有效；
- 审查状态更新失败；
- 需要后续修复审计记录。

这样可以避免已经发生数据写入后仍错误地向用户报告“操作完全失败”。

## 10. 当前真实数据试运行结果

使用以下数据集进行了只读试运行：

```text
backend/.deer-flow/ddprocessing/datasets/ingestion_e9f99b18981b/
```

结果如下：

| 指标 | 数量 |
|---|---:|
| 分层记录总数 | 21 |
| 受影响记录 | 3 |
| 术语替换总数 | 5 |
| 纯格式变化 | 0 |

具体命中：

| 映射规则 | 次数 | 词典领域 |
|---|---:|---|
| `破碎带 → 碎裂岩带` | 4 | structure |
| `绢英岩化 → 绢云母化` | 1 | alteration |

涉及记录：

```text
geology_interval:ZK3002:5
geology_interval:ZK3002:7
geology_interval:ZK3002:9
```

前两条记录分别在 `rock_name` 和 `description` 中命中一次“破碎带”，因此产生四次构造术语替换。

“黄铁矿”“黄铁矿化”等已有文本没有被误改。

需要注意的是，“破碎带 → 碎裂岩带”和“绢英岩化 → 绢云母化”都来自当前项目临时词典，不代表其一定符合正式地质定名规范，最终是否接受应由地质人员在预览中确认。

本次只进行了只读预演，没有为真实数据创建新版本。

## 11. 测试和标准检查

新增 Operator 和 Tool 测试共 20 项，全部通过：

```text
20 passed
```

覆盖内容包括：

- 正常术语替换；
- 最长词优先；
- 重叠匹配；
- 已规范词保护；
- “黄铁矿矿”回归问题；
- 空值处理；
- 词典冲突；
- 映射链拦截；
- 结果可复现性；
- 数据指纹变化检测；
- 原始 DataFrame 不被修改；
- 原始字段不被覆盖；
- Preview 不创建数据版本；
- Apply 创建新版本；
- 确认单防重放；
- 无确认时阻止应用；
- 审计状态更新失败时的部分成功处理。

其他检查结果：

| 检查项 | 结果 |
|---|---|
| Ruff | PASS |
| Python 编译检查 | PASS |
| Skill 标准检查 | PASS |
| Operator 标准检查 | PASS_WITH_CONDITIONS |
| Tool 标准检查 | PASS_WITH_CONDITIONS |

条件项主要包括：

- 新公共 Operator/Tool 尚无已批准的历史契约快照；
- 首次公共化需要人工审批；
- Tool 运行时集成仍需仓库级人工确认。

因此当前状态应表述为：

> MVP 功能实现和自动测试已通过，但公共能力生命周期仍为 `experimental`，尚未完成正式人工批准。

## 12. 本次未修改的内容

本次没有修改之前的数据接入实现，包括：

- 六表建表 Operator；
- `run_data_ingestion.py`；
- 六表公共 Schema；
- 用户已有的数据接入测试；
- 已生成的数据集内容。

本次能力是在数据接入结果之上新增的独立术语规范化阶段。

## 13. 当前限制与后续事项

### 13.1 词典质量是最大限制

当前四类词典合计 67 条映射，属于项目已有的临时词典，并非正式规范。

当前 MVP 解决的是：

```text
项目内部已有映射范围内的用词统一
```

而不是：

```text
依据行业标准完成正式地质定名
```

### 13.2 词典外术语不会被发现

数据中出现词典完全没有收录的术语变体时，MVP 不会自动识别、推荐或替换。

后续可以增加独立的“未登记术语发现—候选推荐—人工确认—词典更新”流程，但不建议直接自动写入词典。

### 13.3 六表版本尚未统一投影

当前确认应用后，结果会写入版本化主数据集，例如：

```text
v2.csv
```

不会同步覆盖：

```text
tables/geology_interval.csv
```

当前约定是：

- `tables/` 下六表作为数据接入原始结构化产物；
- 根级版本 CSV 作为下游处理的版本化数据。

如果前端后续需要持续读取六张表，应设计“版本化六表目录”或表级版本引用，而不是覆盖初始接入产物。

### 13.4 旧词典 Tool 仍然存在

原有操作：

```python
run_lexicon_management(action="apply")
```

目前仍保留。新的定名审查流程应统一使用：

```python
run_terminology_normalization
```

后续建议对旧 `apply` 动作采取以下一种处理方式：

- 标记为 deprecated；
- 内部转发到新的预览确认流程；
- 删除旧 `apply`，只保留 `scan` 和 `keywords`。

### 13.5 Skill 和本地配置的版本控制

当前仓库的以下路径受到 `.gitignore` 规则影响：

```text
skills/custom/*
config.yaml
backend/**/config.yaml
```

本地 Agent 已能发现并使用新 Tool，但如果需要通过 Git 将 Skill 和 Agent Profile 配置分发到其他环境，还需要明确：

- 是否将该 Skill 转为受版本控制的公共 Skill；
- 是否调整忽略规则；
- 或是否通过独立的 Skill 安装和 Agent Profile 发布机制部署。

## 14. 推荐使用流程

在获得正式地质术语规范之前，推荐采用以下流程：

1. 完成数据接入和六表生成；
2. 调用 `run_terminology_normalization(action="preview")`；
3. 展示命中行、替换次数和具体映射；
4. 由地质人员审核当前临时词典产生的替换；
5. 用户明确确认后调用 `apply`；
6. 下游分析直接读取最新 revision 的标准字段（`rock_name` / `description` 已就地更新）；
7. 原始内容保留在上一不可变 revision，供审计、对照和回退。

在正式术语规范缺失的情况下，不建议让系统自动批准词典映射，也不建议自动扩充词典。

