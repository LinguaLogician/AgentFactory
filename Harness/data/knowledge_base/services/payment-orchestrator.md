# payment-orchestrator Service Document

职责：
- 统一封装支付 provider 调用。
- 标准化 provider error code。
- 提供 fallback provider 调度。

排查提示：
- 如果 payment-orchestrator 指标稳定而 checkout-api 出现 provider_timeout，优先检查 checkout-api 请求参数、timeout、重试策略和 feature flag。
- 如果两个服务同时出现 provider_timeout_rate 上升，需要同时检查 provider 网络和主路由。
