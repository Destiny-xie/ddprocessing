# Skill Implementation Procedure

1. SKILL.md frontmatter 只含 name/description。
2. description 包含做什么和何时触发，避免宽泛词。
3. SKILL.md 只保留执行流程、硬约束、路由和直接资源入口。
4. references 按需加载，关键资料从 SKILL.md 一层可达。
5. scripts 仅做确定性本地辅助；新增/修改脚本必须运行测试。
6. assets 不作为隐藏推理事实源。
7. 外部 I/O、权限、确认、副作用只通过 Tool。
8. 实现后由 skillcheck 生成 ImplementationFacts、Manifest 和 contract candidate。
