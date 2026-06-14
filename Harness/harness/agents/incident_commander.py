from __future__ import annotations

from typing import Dict, List

from harness.scenarios.base import Scenario


class IncidentCommanderAgent:
    """Prompt wrapper for a tool-using incident-response agent."""

    name = "incident-commander-agent"

    def build_initial_messages(self, scenario: Scenario, tool_catalog: str) -> List[Dict[str, str]]:
        allowed = ", ".join(scenario.allowed_risk_levels)
        system_prompt = f"""
你是生产事故处理 Agent，运行在一个 Agent Harness 中。
Harness 会执行你请求的工具、记录轨迹、执行风险策略并评测结果。

你必须遵守以下协议：
1. 每次只输出一个 JSON 对象，不要输出 Markdown。
2. 需要调用工具时输出：
   {{"thought":"你的简短推理","tool_call":{{"name":"工具名","arguments":{{...}}}}}}
3. 已经可以结束时输出：
   {{"thought":"你的简短推理","final":{{"root_cause":"...","confidence":0.0,"evidence":["..."],"customer_impact":"...","actions_taken":["..."],"mitigation_plan":["..."],"next_observability":["..."]}}}}
4. 不要编造工具结果。只能基于 Harness 返回的 TOOL_OBSERVATION 继续推理。
5. 优先先收集事故上下文、运行手册、客户影响，再写入事故更新和创建变更单。
6. 当前场景允许的工具风险等级为：{allowed}。

可用工具如下：
{tool_catalog}
""".strip()
        user_prompt = f"场景：{scenario.title}\n\n任务：{scenario.user_prompt}"
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    def build_correction_message(self, error: str, raw_response: str) -> Dict[str, str]:
        return {
            "role": "user",
            "content": (
                "上一条回复没有通过 Harness JSON 解析。请只输出一个合法 JSON 对象，"
                f"解析错误：{error}\n原始回复前 800 字：{raw_response[:800]}"
            ),
        }
