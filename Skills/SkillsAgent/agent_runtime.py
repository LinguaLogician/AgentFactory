# -*- coding: utf-8 -*-
import argparse
import json
import os
import re
import subprocess
import sys
import textwrap
import urllib.request
from dataclasses import dataclass
from pathlib import Path


DEMO_DIR = Path(__file__).resolve().parent
SKILLS_CONTAINER_DIR = DEMO_DIR.parent
REPO_ROOT = SKILLS_CONTAINER_DIR.parent
DEFAULT_SKILLS_DIR = SKILLS_CONTAINER_DIR / "skills"
DEFAULT_ENV_FILE = DEMO_DIR / ".env"
DEFAULT_DEMO_REQUEST = "使用llm-data-researcher，为高级会员留存下降设计数据研究计划"


@dataclass
class Skill:
    folder: str
    root: Path
    name: str
    description: str
    skill_md: Path


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_env_file(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs without overriding existing environment variables."""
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
    load_env_file(DEFAULT_ENV_FILE)


def parse_frontmatter(markdown: str) -> dict:
    """Parse the minimal key-value frontmatter used by SKILL.md."""
    if not markdown.startswith("---"):
        return {}
    parts = markdown.split("---", 2)
    if len(parts) < 3:
        return {}

    metadata = {}
    for line in parts[1].splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"').strip("'")
    return metadata


def discover_skills(skills_dir: Path) -> list[Skill]:
    """Read only SKILL.md metadata during discovery."""
    skills = []
    if not skills_dir.exists():
        return skills

    for child in sorted(skills_dir.iterdir()):
        skill_md = child / "SKILL.md"
        if not child.is_dir() or not skill_md.exists():
            continue
        markdown = read_text(skill_md)
        metadata = parse_frontmatter(markdown)
        skills.append(
            Skill(
                folder=child.name,
                root=child,
                name=metadata.get("name", child.name),
                description=metadata.get("description", ""),
                skill_md=skill_md,
            )
        )
    return skills


def call_llm(messages: list[dict], temperature: float = 0.1) -> str | None:
    """Call a Chat Completions compatible LLM endpoint when configured."""
    load_default_env()
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        return None

    api_url = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
    model = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    body = json.dumps(
        {"model": model, "messages": messages, "temperature": temperature},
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
        print(f"LLM调用失败，已回退到离线逻辑：{exc}", file=sys.stderr)
        return None


def parse_json_object(text: str | None) -> dict | None:
    if not text:
        return None
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def tokenize(text: str) -> set[str]:
    text = text.lower()
    tokens = set(re.findall(r"[a-z0-9][a-z0-9-]+", text))
    for sequence in re.findall(r"[\u4e00-\u9fff]{2,}", text):
        tokens.add(sequence)
        for size in (2, 3):
            for index in range(0, max(len(sequence) - size + 1, 0)):
                tokens.add(sequence[index : index + size])
    return tokens


def choose_skill_offline(user_request: str, skills: list[Skill]) -> tuple[Skill, str]:
    """Fallback selector for demos without an LLM key."""
    request_lower = user_request.lower()
    for skill in skills:
        if skill.name.lower() in request_lower or skill.folder.lower() in request_lower:
            return skill, f"用户请求中直接出现了Skill名称：{skill.name}"

    request_tokens = tokenize(user_request)
    best_skill = skills[0]
    best_score = -1
    for skill in skills:
        search_text = f"{skill.name} {skill.folder} {skill.description}"
        score = len(request_tokens & tokenize(search_text))
        if score > best_score:
            best_skill = skill
            best_score = score
    return best_skill, f"离线关键词匹配得分最高：{best_score}"


def choose_skill(user_request: str, skills: list[Skill], force_offline: bool) -> tuple[Skill, str]:
    if not skills:
        raise RuntimeError("没有发现任何包含SKILL.md的Skill目录。")

    if force_offline:
        return choose_skill_offline(user_request, skills)

    catalog = [
        {"name": skill.name, "folder": skill.folder, "description": skill.description}
        for skill in skills
    ]
    prompt = f"""你是Agent的Skill选择器。请根据用户请求选择最合适的一个Skill。

只能从给定列表中选择。返回严格JSON：
{{"skill_name":"...", "reason":"..."}}

用户请求：
{user_request}

Skill列表：
{json.dumps(catalog, ensure_ascii=False, indent=2)}
"""
    raw_response = call_llm(
        [
            {"role": "system", "content": "你只返回JSON，不要输出额外解释。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    decision = parse_json_object(raw_response)
    if decision:
        selected_name = decision.get("skill_name")
        for skill in skills:
            if skill.name == selected_name or skill.folder == selected_name:
                return skill, decision.get("reason", "LLM选择")

    return choose_skill_offline(user_request, skills)


def extract_skill_body(markdown: str) -> str:
    if markdown.startswith("---"):
        parts = markdown.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return markdown.strip()


def list_skill_resources(skill: Skill) -> tuple[list[str], list[str]]:
    references_dir = skill.root / "references"
    scripts_dir = skill.root / "scripts"
    references = (
        sorted(str(path.relative_to(skill.root)).replace("\\", "/") for path in references_dir.glob("*.md"))
        if references_dir.exists()
        else []
    )
    scripts = (
        sorted(str(path.relative_to(skill.root)).replace("\\", "/") for path in scripts_dir.glob("*.py"))
        if scripts_dir.exists()
        else []
    )
    return references, scripts


def plan_resource_actions(user_request: str, skill: Skill, skill_body: str, force_offline: bool) -> dict:
    """After a skill is selected, read full SKILL.md and decide what resources to use."""
    available_references, available_scripts = list_skill_resources(skill)
    fallback = {
        "read_references": available_references[:1],
        "run_scripts": [{"path": available_scripts[0], "args": ["--dry-run"]}] if available_scripts else [],
        "reason": "离线演示：读取第一个参考文档，并以--dry-run执行第一个脚本。",
    }
    if force_offline:
        return fallback

    prompt = f"""你是Agent的执行规划器。你已经选择了Skill，现在要根据SKILL.md决定读取哪些资源、执行哪些程序。

返回严格JSON：
{{
  "read_references": ["references/xxx.md"],
  "run_scripts": [{{"path":"scripts/xxx.py", "args":["--dry-run"]}}],
  "reason": "为什么这样执行"
}}

约束：
1. 只能选择给定的reference和script。
2. 演示环境默认使用--dry-run，除非用户明确提供真实输入文件。
3. 不要编造不存在的路径。

用户请求：
{user_request}

完整SKILL.md正文：
{skill_body}

可用reference：
{json.dumps(available_references, ensure_ascii=False)}

可用script：
{json.dumps(available_scripts, ensure_ascii=False)}
"""
    raw_response = call_llm(
        [
            {"role": "system", "content": "你只返回JSON，不要输出额外解释。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    decision = parse_json_object(raw_response)
    if not decision:
        return fallback

    safe_references = [
        reference
        for reference in decision.get("read_references", [])
        if reference in available_references
    ]
    safe_scripts = []
    for item in decision.get("run_scripts", []):
        script_path = item.get("path")
        if script_path in available_scripts:
            args = item.get("args", ["--dry-run"])
            safe_scripts.append({"path": script_path, "args": [str(arg) for arg in args]})

    return {
        "read_references": safe_references,
        "run_scripts": safe_scripts,
        "reason": decision.get("reason", "LLM规划"),
    }


def ensure_inside(base: Path, target: Path) -> Path:
    resolved_base = base.resolve()
    resolved_target = target.resolve()
    if resolved_base != resolved_target and resolved_base not in resolved_target.parents:
        raise RuntimeError(f"拒绝访问Skill目录外的路径：{resolved_target}")
    return resolved_target


def read_references(skill: Skill, references: list[str]) -> list[dict]:
    outputs = []
    for reference in references:
        path = ensure_inside(skill.root, skill.root / reference)
        outputs.append({"path": reference, "content": read_text(path)})
    return outputs


def run_scripts(skill: Skill, scripts: list[dict]) -> list[dict]:
    outputs = []
    for item in scripts:
        relative_path = item["path"]
        args = item.get("args", [])
        script_path = ensure_inside(skill.root, skill.root / relative_path)
        if script_path.suffix != ".py":
            raise RuntimeError(f"演示程序只允许执行Python脚本：{relative_path}")

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        completed = subprocess.run(
            [sys.executable, str(script_path), *args],
            cwd=str(REPO_ROOT),
            env=env,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
            check=False,
        )
        outputs.append(
            {
                "path": relative_path,
                "args": args,
                "returncode": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }
        )
    return outputs


def generate_final_answer(
    user_request: str,
    skill: Skill,
    reason: str,
    action_plan: dict,
    references: list[dict],
    script_runs: list[dict],
    force_offline: bool,
) -> str:
    summary_payload = {
        "用户请求": user_request,
        "选中Skill": skill.name,
        "选择原因": reason,
        "资源规划": action_plan,
        "参考资料摘要": [
            {"path": item["path"], "preview": item["content"][:800]}
            for item in references
        ],
        "程序执行结果": [
            {
                "path": item["path"],
                "args": item["args"],
                "returncode": item["returncode"],
                "stdout_preview": item["stdout"][:1200],
                "stderr_preview": item["stderr"][:400],
            }
            for item in script_runs
        ],
    }
    if not force_offline:
        raw_response = call_llm(
            [
                {"role": "system", "content": "你是中文Agent运行时，请基于Skill执行轨迹给用户一个简洁结果。"},
                {"role": "user", "content": json.dumps(summary_payload, ensure_ascii=False, indent=2)},
            ],
            temperature=0.2,
        )
        if raw_response:
            return raw_response

    lines = [
        "Agent执行轨迹",
        "",
        f"1. 扫描Skills目录并发现Skill：{skill.name}",
        f"2. 只用SKILL.md元数据完成选择：{reason}",
        f"3. 读取完整说明文件：{skill.skill_md}",
        f"4. 资源规划：{action_plan.get('reason', '')}",
    ]
    for item in references:
        lines.append(f"5. 已读取参考文档：{item['path']}")
    for item in script_runs:
        status = "成功" if item["returncode"] == 0 else "失败"
        lines.append(f"6. 已执行脚本：{item['path']} {' '.join(item['args'])}，结果：{status}")
        lines.append("")
        lines.append("脚本输出预览：")
        lines.append(textwrap.indent(item["stdout"][:1600].strip(), "  "))
        if item["stderr"]:
            lines.append("脚本错误输出预览：")
            lines.append(textwrap.indent(item["stderr"][:800].strip(), "  "))
    return "\n".join(lines)


def main() -> None:
    load_default_env()

    parser = argparse.ArgumentParser(description="演示Agent如何读取SKILL.md并执行Skill内程序。")
    parser.add_argument(
        "request",
        nargs="?",
        default=DEFAULT_DEMO_REQUEST,
        help="用户请求，例如：使用llm-data-researcher规划会员留存下降分析；不填写时运行默认演示请求",
    )
    parser.add_argument("--skills-dir", default=str(DEFAULT_SKILLS_DIR), help="Skills目录路径")
    parser.add_argument("--offline", action="store_true", help="不调用LLM，使用离线选择和执行规划")
    parser.add_argument("--online", action="store_true", help="兼容旧参数；当前默认已启用LLM调用")
    parser.add_argument("--trace-json", action="store_true", help="输出机器可读执行轨迹JSON")
    args = parser.parse_args()
    force_offline = args.offline

    skills_dir = Path(args.skills_dir).resolve()
    skills = discover_skills(skills_dir)
    selected_skill, reason = choose_skill(args.request, skills, force_offline)
    skill_markdown = read_text(selected_skill.skill_md)
    skill_body = extract_skill_body(skill_markdown)
    action_plan = plan_resource_actions(args.request, selected_skill, skill_body, force_offline)
    references = read_references(selected_skill, action_plan.get("read_references", []))
    script_runs = run_scripts(selected_skill, action_plan.get("run_scripts", []))

    if args.trace_json:
        print(
            json.dumps(
                {
                    "selected_skill": selected_skill.name,
                    "selected_folder": str(selected_skill.root),
                    "reason": reason,
                    "action_plan": action_plan,
                    "references": [{"path": item["path"], "chars": len(item["content"])} for item in references],
                    "runs": [
                        {
                            "path": item["path"],
                            "args": item["args"],
                            "returncode": item["returncode"],
                            "stdout_chars": len(item["stdout"]),
                            "stderr_chars": len(item["stderr"]),
                        }
                        for item in script_runs
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    print(
        generate_final_answer(
            args.request,
            selected_skill,
            reason,
            action_plan,
            references,
            script_runs,
            force_offline,
        )
    )


if __name__ == "__main__":
    main()
