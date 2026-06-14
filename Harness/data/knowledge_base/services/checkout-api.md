# checkout-api Service Document

职责：
- 接收购物车结算请求。
- 调用 payment-orchestrator 执行支付确认。
- 将支付状态回写订单上下文。

关键 SLO：
- Payment confirmation p95 latency < 600ms。
- Payment confirmation error_rate < 1%。
- provider_timeout_rate < 0.5%。

高风险配置：
- `payment_provider_retry_v2` 控制新重试调度器。
- Provider timeout 默认值为 4200ms。低于 3000ms 可能导致 UnionPay-A 在晚高峰超时。
- `payment_fallback_provider_b` 应在 provider A 波动时保持开启。

Owner：payments-platform-oncall。
