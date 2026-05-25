from __future__ import annotations

from typing import Any

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel


console = Console()


def extract_state(result: Any) -> dict[str, Any]:
    if hasattr(result, "value"):
        value = result.value
    else:
        value = result
    return value if isinstance(value, dict) else {"result": value}


def message_content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                text = item.get("text") or item.get("content")
                if text:
                    parts.append(str(text))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(content)


def final_message_text(result: Any) -> str:
    state = extract_state(result)
    messages = state.get("messages") or []
    if not messages:
        return message_content_to_text(state.get("result", ""))
    last = messages[-1]
    content = getattr(last, "content", None)
    if content is None and isinstance(last, dict):
        content = last.get("content")
    return message_content_to_text(content)


def print_final(result: Any, title: str = "Final Result") -> None:
    text = final_message_text(result)
    console.print(Panel(Markdown(text), title=title, border_style="green"))
    state = extract_state(result)
    files = state.get("files")
    if isinstance(files, dict) and files:
        console.print(Panel("\n".join(sorted(files.keys())), title="Virtual Files", border_style="cyan"))
