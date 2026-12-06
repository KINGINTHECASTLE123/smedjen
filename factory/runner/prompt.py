"""Render the agent prompt from factory/prompts/agent-task.md.

Same template and placeholders as factory/scripts/manual_start.sh:
{{number}}, {{title}}, {{spec}}, {{comments}}. The comments are the job's
`answers` (Jacob's text, oldest first), joined by blank lines.
"""

from __future__ import annotations

import re
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "prompts" / "agent-task.md"
_PLACEHOLDER = re.compile(r"\{\{(number|title|spec|comments)\}\}")


def render(issue: int, title: str, spec_markdown: str, answers: list[str], template: Path = TEMPLATE) -> str:
    comments = "\n\n".join(a.strip() for a in answers if a and a.strip())
    values = {
        "number": str(issue),
        "title": title,
        "spec": spec_markdown.strip(),
        "comments": comments or "_None._",
    }
    text = Path(template).read_text(encoding="utf-8")
    # One pass, so placeholder-like text inside the spec or comments stays as it is.
    return _PLACEHOLDER.sub(lambda m: values[m.group(1)], text)


def render_request(request: dict, template: Path = TEMPLATE) -> str:
    return render(
        request["issue"],
        request.get("title", ""),
        request.get("spec_markdown", ""),
        list(request.get("answers") or []),
        template,
    )
