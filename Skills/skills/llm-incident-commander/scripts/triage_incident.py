import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path


DEFAULT_INPUT = {
    "故障标题": "支付成功率下降",
    "开始时间": "21:05",
    "核心指标": {
        "支付成功率": "98.7% -> 91.2%",
        "p95延迟": "480ms -> 1900ms",
        "错误码": ["ROUTE_NOT_FOUND", "CHANNEL_TIMEOUT", "SIGNATURE_INVALID"],
    },
    "近期变更": ["20:50 发布支付路由配置v37", "20:40 渠道B开启新商户白名单", "19:30 订单服务扩容"],
    "用户影响": ["高价值商户A投诉", "部分订单停留在待支付"],
    "可用动作": ["回滚路由配置", "切换渠道B到备用通道", "暂停新商户白名单"],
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
    return f"""你是线上故障指挥Agent。请基于输入组织排查，但不要凭空确认根因。

要求：
1. 区分事实、推断和待验证事项。
2. 生成假设矩阵：假设、支持证据、反证、验证动作、止血动作、风险。
3. 按信息增益和操作风险排序下一步。
4. 输出内部沟通稿和复盘草案。

故障输入：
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
                {"role": "system", "content": "你是严谨的中文线上故障指挥Agent。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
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
- 当前态势：支付链路成功率显著下降，近期路由配置变更与路由错误码高度相关。
- 优先验证：配置v37差异、渠道B白名单命中、错误码按渠道和商户分布、订单状态回写延迟。
- 止血建议：先准备回滚路由配置；若渠道B错误集中，则切备用通道并观察10分钟。
- 沟通稿：已识别支付成功率异常，正在验证路由配置和渠道超时两个方向，下一次更新在15分钟后。
"""


def main() -> None:
    load_default_env()

    parser = argparse.ArgumentParser(description="生成LLM故障排查提示词并可调用LLM。")
    parser.add_argument("--input", help="故障JSON文件路径")
    parser.add_argument("--dry-run", action="store_true", help="只打印提示词和离线示例，不调用LLM")
    args = parser.parse_args()

    prompt = build_prompt(read_input(args.input))
    result = None if args.dry_run else call_llm(prompt)
    print(result or offline_example(prompt))


if __name__ == "__main__":
    main()
