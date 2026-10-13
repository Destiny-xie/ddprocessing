# 模板校验与实例物化

模板允许使用 `null` 和空列表表达待填写字段，因此校验分为两种模式：

1. **template 模式**：验证文件可解析、核心必填键齐全、没有 Schema 外未知键，并且相应正式 Schema 存在；占位值本身不按 final 约束验证。执行 `python automation/validate_standard_package.py`。
2. **final 模式**：将所有占位符替换为真实值后，使用对应正式 Schema 校验：
   - `tool-spec.yaml` → `tool-spec.schema.json`
   - `registry-record.yaml` → `registry-record.schema.json`
   - `tool-change-record.yaml` → `tool-change-record.schema.json`
   - `tool-boundary-card.yaml` → `tool-boundary-card.schema.json`
   - `tool-test-evidence.yaml` → `tool-test-evidence.schema.json`

不得通过放宽正式 Schema 让未物化模板通过，也不得把包含 `null` 占位符的模板当作发布事实源。

`tool-spec.yaml` 模板只展开核心必填字段；Capability 相关合同应在触发时新增，不应预先生成大量 `not_applicable` 占位块。
