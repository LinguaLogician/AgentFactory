import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path


DEFAULT_INPUT = {
    "目标": "三个月内上线智能客服工单自动分派MVP",
    "业务指标": ["高价值客户首次响应时间下降30%", "普通客户平均等待时长不增加", "客服主管可解释每次分派"],
    "约束": ["不能直接替代人工主管", "必须支持人工改派", "上线初期只覆盖在线客服渠道"],
    "已知系统": ["工单系统", "客户等级系统", "客服排班系统", "质检系统"],
    "风险线索": ["客户等级数据有延迟", "历史工单标签不稳定", "客服团队担心被算法强制派单"],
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
    return f"""你是需求规划Agent。请把下面的复杂业务目标拆解为可执行需求方案。

要求：
1. 先列出关键假设和待确认问题。
2. 用“发散、收敛、反驳”三段展示LLM推理结果。
3. 输出MVP范围、里程碑、用户故事、验收标准、风险和验证实验。
4. 不确定的信息必须标注为假设，不能伪造事实。

业务输入：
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
                {"role": "system", "content": "你是严谨的中文需求规划Agent。"},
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
- MVP范围：工单分类、优先级评分、人工兜底、分派解释、队列监控。
- 里程碑：第1阶段完成历史工单回放；第2阶段完成灰度队列；第3阶段完成效果评估与上线门禁。
- 关键风险：等级数据延迟、标签质量不稳定、客服负载不均、普通客户体验下降。
- 下一步：确认指标口径，抽样检查历史标签，设计人工改派流程，定义灰度退出条件。
"""


def main() -> None:
    load_default_env()

    parser = argparse.ArgumentParser(description="生成LLM需求规划提示词并可调用LLM。")
    parser.add_argument("--input", help="业务目标JSON文件路径")
    parser.add_argument("--dry-run", action="store_true", help="只打印提示词和离线示例，不调用LLM")
    args = parser.parse_args()

    prompt = build_prompt(read_input(args.input))
    result = None if args.dry_run else call_llm(prompt)
    print(result or offline_example(prompt))


if __name__ == "__main__":
    main()
