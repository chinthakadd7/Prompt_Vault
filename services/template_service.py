"""Detect {PLACEHOLDER} variables and render a completed prompt (templates are never modified)."""
import re
from typing import Dict, List

PLACEHOLDER_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def find_placeholders(text: str) -> List[str]:
    """Unique placeholder names in order of first appearance."""
    return list(dict.fromkeys(PLACEHOLDER_RE.findall(text or "")))


def render(text: str, values: Dict[str, str]) -> str:
    """Replace placeholders that have a non-empty value; leave the others visible."""
    def sub(match):
        value = values.get(match.group(1), "")
        return value if value.strip() else match.group(0)

    return PLACEHOLDER_RE.sub(sub, text or "")
