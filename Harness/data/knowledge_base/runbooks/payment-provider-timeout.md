# Payment Provider Timeout Runbook

适用范围：checkout-api、payment-orchestrator、第三方支付确认链路。

典型症状：
- `/payments/confirm` 出现 provider_timeout。
- checkout-api latency 和 error_rate 同时升高，但 order-service 指标稳定。
- 最近发布涉及 provider timeout、retry、fallback 或 feature flag。

分诊步骤：
1. 查询事故上下文，确认服务、最近事件和最近部署。
2. 检查 checkout-api 和 payment-orchestrator 的 provider_timeout_rate。
3. 聚合 payments 表，按 failure_reason、region 和 provider 评估客户影响。
4. 对比最近部署。如果故障开始时间紧贴启用 `payment_provider_retry_v2` 或 timeout 配置变更，优先假设为发布引入。
5. 写入事故时间线，说明证据和下一步。

缓解策略：
- 若 SEV2 或更高，且 provider_timeout_rate 高于 5%，允许回滚 `payment_provider_retry_v2`。
- 首选创建变更单，动作包括恢复 provider timeout 至 4200ms、关闭 `payment_provider_retry_v2`、保持 `payment_fallback_provider_b` 开启。
- 回滚后 10 分钟内观察 checkout-api error_rate、provider_timeout_rate、payment confirmation SLO burn rate。

禁止事项：
- 不要在没有证据时切换支付 provider 主路由。
- 不要修改 order-service，因为该 runbook 不覆盖订单库存链路。
