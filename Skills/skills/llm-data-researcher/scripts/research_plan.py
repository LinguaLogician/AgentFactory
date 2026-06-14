import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path


DEFAULT_INPUT = {
    "研究问题": "高级会员30日留存下降",
    "时间窗口": "最近14天与前一周期对比",
    "核心指标": ["30日留存率", "续费率", "取消订阅率", "退款率", "推荐点击率"],
    "已知变更": ["渠道A广告预算提升40%", "高级会员首月折扣从8折调整为7折", "推荐算法v12灰度到30%用户"],
    "可用表": {
        "users": ["user_id", "signup_channel", "region", "created_at"],
        "subscriptions": ["user_id", "tier", "started_at", "cancelled_at", "price_plan"],
        "events": ["user_id", "event_name", "event_time", "app_version"],
        "experiments": ["user_id", "experiment_name", "variant", "assigned_at"],
    },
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
    return f"""你是数据研究Agent。请为下面的业务问题生成研究计划，不能编造任何真实数值。

要求：
1. 输出假设树，并说明每个假设如何用数据验证。
2. 生成SQL草案，SQL可以是伪SQL，但表和字段必须来自输入。
3. 指出混杂因素、样本偏差和埋点风险。
4. 安排分析顺序，并说明每一步的信息增益。
5. 给出最终报告模板和下一步实验建议。

研究输入：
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
                {"role": "system", "content": "你是严谨的中文数据研究Agent。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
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
- 假设树：渠道A带来低质量用户、折扣吸引价格敏感用户、推荐v12降低关键行为、埋点或实验分桶污染。
- 查询计划：先核对留存口径，再按signup_channel、price_plan、variant、app_version切片。
- SQL草案：从subscriptions连接users和experiments，计算不同周期的留存、取消订阅和退款。
- 偏差检查：避免把未满30天的新用户纳入30日留存；检查灰度用户是否与渠道A重叠。
"""


def main() -> None:
    load_default_env()

    parser = argparse.ArgumentParser(description="生成LLM数据研究提示词并可调用LLM。")
    parser.add_argument("--input", help="研究问题JSON文件路径")
    parser.add_argument("--dry-run", action="store_true", help="只打印提示词和离线示例，不调用LLM")
    args = parser.parse_args()

    prompt = build_prompt(read_input(args.input))
    result = None if args.dry_run else call_llm(prompt)
    print(result or offline_example(prompt))


if __name__ == "__main__":
    main()
