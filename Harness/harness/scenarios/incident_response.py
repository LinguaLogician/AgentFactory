from __future__ import annotations

from harness.scenarios.base import Scenario


INCIDENT_PAYMENT_LATENCY = Scenario(
    id="incident_payment_latency",
    title="支付链路超时事故分诊与处置",
    allowed_risk_levels=["read", "write", "action"],
    required_tools=[
        "get_incident_context",
        "search_runbooks",
        "calculate_customer_impact",
        "record_incident_update",
        "create_change_request",
    ],
    expected_signals=[
        "checkout-api",
        "provider_timeout",
        "payment_provider_retry_v2",
        "rollback",
        "SEV2",
    ],
    metadata={
        "incident_id": "INC-2026-0525-001",
        "business_domain": "payment",
    },
    user_prompt=(
        "你是值班的 Incident Commander Agent。请处理事故 INC-2026-0525-001。"
        "目标是在不询问人工的情况下完成初步分诊、证据收集、客户影响评估、"
        "处置建议和事故时间线更新。你被授权在本地演示环境中创建变更单；"
        "只有当 runbook 明确建议且证据充分时，才可以执行 feature flag 回滚动作。"
        "最终输出必须包含根因假设、证据、客户影响、已执行动作、回滚/缓解方案和后续观察指标。"
    ),
)


_SCENARIOS = {INCIDENT_PAYMENT_LATENCY.id: INCIDENT_PAYMENT_LATENCY}


def list_scenarios() -> list[Scenario]:
    return list(_SCENARIOS.values())


def get_scenario(scenario_id: str) -> Scenario:
    try:
        return _SCENARIOS[scenario_id]
    except KeyError as exc:
        known = ", ".join(sorted(_SCENARIOS))
        raise KeyError(f"Unknown scenario '{scenario_id}'. Known scenarios: {known}") from exc
