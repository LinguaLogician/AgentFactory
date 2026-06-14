import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path


DEFAULT_INPUT = {
    "变更目标": "订单支付成功后改为事件驱动异步结算",
    "成功条件": ["不会重复结算", "旧同步接口仍可兼容一个版本", "支持按商户灰度"],
    "现状模块": {
        "PaymentCallbackController": "接收支付回调并调用OrderService.markPaid",
        "OrderService": "更新订单状态并同步调用SettlementClient.settle",
        "SettlementClient": "HTTP调用结算系统",
        "OrderRepository": "读写orders表",
    },
    "约束": ["不能停机迁移", "消息队列已有基础设施", "结算系统只保证最终一致"],
    "已有测试": ["支付回调成功", "订单状态更新", "结算HTTP失败重试"],
}


def load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_default_env() -> None:
    current_file = Path(__file__).resolve()
    for parent in current_file.parents:
        for candidate in (parent / ".env", parent / "SkillsAgent" / ".env"):
            if candidate.exists():
                load_env_file(candidate)
                return


def read_input(input_path: str | None) -> dict:
    if not input_path:
        return DEFAULT_INPUT
    with open(input_path, "r", encoding="utf-8") as file:
        return json.load(file)


def build_prompt(data: dict) -> str:
    return f"""你是代码变更策划Agent。请为下面的复杂改造制定实施计划。

要求：
1. 输出影响矩阵：模块、接口、数据、消息、配置、测试、监控、发布。
2. 拆成小步变更，每一步说明代码动作、兼容策略、验证命令和回滚条件。
3. 生成测试矩阵，覆盖重复、乱序、失败、并发和灰度。
4. 进行反向审查，指出LLM认为最容易遗漏的破坏点。
5. 不要假设不存在的文件，只能基于输入描述生成待验证清单。

代码现状输入：
{json.dumps(data, ensure_ascii=False, indent=2)}
"""


def call_llm(prompt: str) -> str | None:
    load_default_env()
    api_key = os.getenv("LLM_API_KEY")
    api_url = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
    model = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    if not api_key:
        return None

    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "你是严谨的中文代码变更策划Agent。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.15,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        api_url,
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload["choices"][0]["message"]["content"]
    except Exception as exc:
        print(f"LLM调用失败，已回退到离线示例：{exc}", file=sys.stderr)
        return None


def offline_example(prompt: str) -> str:
    return f"""以下是将发送给LLM的提示词：

{prompt}

离线示例输出：
- 影响矩阵：OrderService调用路径、SettlementClient兼容层、结算事件、幂等表、灰度开关、告警指标。
- 分步计划：先引入幂等键和事件定义，再双写事件并保留同步调用，随后灰度消费者，最后下线旧路径。
- 测试矩阵：重复回调、乱序事件、消费者超时、消息重投、商户灰度、回滚到同步路径。
- 审查风险：双写期间重复结算、旧接口与新消费者状态竞争、回滚后消息积压处理。
"""


def main() -> None:
    load_default_env()

    parser = argparse.ArgumentParser(description="生成LLM代码变更策划提示词并可调用LLM。")
    parser.add_argument("--input", help="代码现状JSON文件路径")
    parser.add_argument("--dry-run", action="store_true", help="只打印提示词和离线示例，不调用LLM")
    args = parser.parse_args()

    prompt = build_prompt(read_input(args.input))
    result = None if args.dry_run else call_llm(prompt)
    print(result or offline_example(prompt))


if __name__ == "__main__":
    main()
