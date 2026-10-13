# DDProcessing Workflow 架构方案对比

## 背景

当前 DDProcessing Agent 的工作流引导完全通过 `prompt.py` 中的硬编码字符串实现。
随着后续扩展（钻孔、化探、遥感等新领域），需要重新审视 workflow 的维护性和扩展性。

本文档对比三种方案，并给出推荐。

---

## 现状分析

### 当前实现方式

`prompt.py` 中通过 `_build_workflow()`、`_build_domain_tools()`、`_build_repair_rules()` 等函数生成纯文本字符串，注入 `SYSTEM_PROMPT_TEMPLATE`。同时 `skills/custom/ddprocessing/*/SKILL.md` 中也包含工具列表和工作流指引。

**问题**：同一份信息在三个地方维护：

```
prompt.py   _build_workflow()      → "六个阶段：画像→质控→矿化..."
prompt.py   _build_domain_tools()  → "工具按功能分为五组：数据画像(5个)..."
SKILL.md    allowed-tools          → [check_sample_length, check_depth_overlap, ...]
SKILL.md    Instructions/Workflow  → "1.了解范围 2.按需检测 3.分级汇报"
```

新增一个工具需要同步修改 3~4 个文件，维护成本随领域数量线性增长。

### deer-flow 已有机制

deer-flow 框架自带 Skills 系统（`deerflow/skills/`），提供了：
- `SKILL.md` 的自动扫描与加载
- `Skill` dataclass（name, description, allowed-tools, category）
- 缓存与热更新
- Agent 系统提示中的 Progressive Loading 注入

但 Skills 系统**缺少**跨 Skill 的编排能力：阶段顺序、依赖关系、跳过条件、人工确认点。

---

## 三种方案对比

### 方案 A：保持现状（硬编码字符串）

在 `prompt.py` 中继续用 `_build_xxx()` 生成文本。

**优点**：
- 实现最简单，无额外文件
- LLM 接收自然语言，灵活判断
- 无新概念，团队容易理解

**缺点**：
- 新增工具/领域需修改 `prompt.py`
- 工具列表与 SKILL.md 重复维护
- 工作流结构不可被 GUI 解析
- 无法做机器可读的阶段校验

**适用场景**：单领域、工具数量稳定、无 GUI 工作流渲染需求。

---

### 方案 B：独立 YAML 工作流文件

将工作流定义从 Python 代码中剥离为 YAML 文件，`prompt.py` 变为纯渲染器。

```yaml
# workflows/ddprocessing_v1.yaml
workflow_id: ddprocessing_v1
domain: mineral_exploration
stages:
  - id: quality
    name: 数据质控
    required: true
    skill: quality-check
    depends_on: [profile]
    allow_human_review: true
    tools:
      - check_depth_overlap
      - check_sample_length
      # ...
```

新增领域只需添加 YAML 文件 + 对应 SKILL.md 目录，不动 Agent 主体。

**优点**：
- 工作流即数据，非技术人员可编辑
- 新增领域加文件不动代码
- 结构化，GUI 可解析
- Git 友好的纯文本格式

**缺点**：
- 新增文件格式，需要 YAML 解析器 + Schema 校验
- 字符串引用工具名（脆弱，IDE 无补全）
- `allowed-tools` 在 YAML 和 SKILL.md 各写一份，仍未消除重复
- 缺少类型检查，拼写错误到运行时才发现

---

### 方案 C：Python Dataclass Registry + 渲染器（推荐）

用 Python dataclass 定义工作流结构，既做类型安全的数据源，也做 prompt 和 GUI 的单一真相源。

```python
# workflows/registry.py
@dataclass
class StageDef:
    id: str
    name: str
    order: int
    required: bool = True
    skill: str | None = None           # 对应 SKILL.md name
    tools: list[str] = field(default_factory=list)
    allow_human_review: bool = False
    depends_on: list[str] = field(default_factory=list)
    description: str = ""

WORKFLOW = {
    "id": "ddprocessing_v1",
    "domain": "mineral_exploration",
    "stages": [
        StageDef(id="profile", name="数据画像", order=1, ...),
        StageDef(id="quality", name="数据质控", order=2, ...),
        # ...
    ],
}(考虑流程变化的情况)
```

渲染层将 registry 转为 LLM 可读的 prompt 文本和 GUI 可消费的 JSON。

**优点**：
- 类型安全，IDE 补全 + mypy 检查
- 单一真相源：prompt 文本 + GUI JSON 从同一份数据生成
- 复用 deer-flow 热更新机制（import 自然重载）
- SKILL.md 保留各 skill 细节，registry 只做阶段级编排，不重复 `allowed-tools`
- 可直接引用 Python 对象（非字符串），重构时 IDE 自动改名

**缺点**：
- 非开发人员无法直接编辑（但可通过 GUI 配置界面间接操作）
- 后续如需 YAML，可加一层序列化（dataclass ↔ YAML），架构零破坏

---

## 综合对比

| 维度 | A: 硬编码字符串 | B: 独立 YAML | **C: Python Registry** |
|------|----------------|-------------|----------------------|
| 新增工具改动点 | 3~4 处 | 3 处 | **2 处**（registry + config.yaml） |
| 新增领域改动点 | 改 prompt.py | 加 YAML + SKILL.md | **加 registry 模块 + SKILL.md** |
| 类型安全 | ❌ | ❌ | ✅ **dataclass + mypy** |
| GUI 可消费 | ❌ | ✅ 结构化 | ✅ **dict → JSON 原生** |
| LLM 灵活性 | ✅ 自然语言 | ⚠️ 需渲染 | ✅ **渲染函数输出自然语言** |
| SKILL.md 关系 | 信息重复 | 信息重复 | **互补不重复** |
| 非开发人员编辑 | ❌ | ✅ | ⚠️ 需 GUI 辅助 |
| 框架热更新复用 | ❌ | 需自己实现 | ✅ **import 自然继承** |

---

## 推荐策略

**当前阶段（单领域 + 6 阶段）采用方案 A 继续使用**——现有的 `_build_workflow()` 足够清晰，不需要引入新抽象。

**当满足以下任一条件时切换到方案 C**：

1. 新增第二个领域（如化探数据处理）
2. 自定义前端需要渲染工作流阶段结构
3. 工具数量超过 50 个，手动维护 prompt 字符串成本不可接受

**方案 B（YAML）暂不采用**——在当前阶段引入 YAML 的维护成本（解析器、Schema 校验、IDE 支持）高于收益。如果未来非开发人员确实需要编辑工作流，可以在方案 C 的 dataclass 基础上增加 YAML 序列化层（`dataclass → YAML → dataclass`），作为方案 C 的扩展而非替代。

---

## 迁移路径

从方案 A 到方案 C 的迁移步骤：

1. 新建 `app/ddprocessing/workflows/` 目录
2. 将 `prompt.py` 中 `_build_workflow()` 的阶段描述提取为 `registry.py` 的 `StageDef` 列表
3. 新建 `renderer.py`，实现 `render_workflow_prompt()` 和 `render_domain_tools_prompt()`
4. 修改 `prompt.py` 的 `_build_workflow()` 和 `_build_domain_tools()` 为调用渲染器
5. 新增 `GET /api/ddprocessing/workflow` 端点，直接返回 registry 的 dict 形式
6. 删除 `prompt.py` 中不再需要的手写工具清单

迁移过程不影响 Agent 运行——prompt 文本渲染结果与迁移前完全一致。
