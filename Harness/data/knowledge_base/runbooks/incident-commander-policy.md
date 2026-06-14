# Incident Commander Policy

Agent 可以在演示环境中执行以下动作：
- 读取 SQLite 运维数据、服务指标、事件、支付流水和发布记录。
- 搜索并读取本地 runbook。
- 写入 incident_updates，记录当前判断和下一步。
- 创建 change_requests，要求包含清晰的 rollback_plan。
- 对于 feature flag，只能在 runbook 明确允许、事故等级为 SEV2 或更高、且观测数据支持该动作时执行。

最终报告需要包含：
- 根因假设和置信度。
- 关键证据，必须来自工具观察。
- 客户影响，必须包含失败数量、失败率或影响区域。
- 已执行动作。
- 缓解或回滚计划。
- 后续观察指标。
