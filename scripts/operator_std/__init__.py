"""Operator 标准 v2.3-candidate_cc 检查与生成工具集。

本包提供 automation/README.md 中责任表所列检查器的可执行实现，
以及 manifest / contract_snapshot 生成器。检查逻辑与仓库解耦，
路径通过 scripts/operator-config.yaml 配置。规则 ID 与 standards/operator/rules.yaml 一致。
"""

__version__ = "2.3-candidate_cc"
