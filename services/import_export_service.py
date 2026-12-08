"""JSON export / import with validation and duplicate protection."""
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List

from services.prompt_service import PromptService, ValidationError

FORMAT_NAME = "PromptVault"
FORMAT_VERSION = 1
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_PROMPTS = 20_000


@dataclass
class ImportResult:
    imported: int = 0
    skipped_duplicates: int = 0
    invalid: List[str] = field(default_factory=list)


def _valid_timestamp(value):
    try:
        datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
        return str(value)
    except ValueError:
        return None


def export_prompts(service: PromptService, path) -> int:
    prompts = service.list_prompts(sort="Alphabetical")
    data = {
        "app": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "categories": [c.name for c in service.list_categories()],
        "prompts": [
            {
                "title": p.title, "description": p.description, "content": p.content,
                "category": p.category_name if p.category_id else "", "tags": p.tags,
                "is_favorite": p.is_favorite, "created_at": p.created_at, "updated_at": p.updated_at,
            }
            for p in prompts
        ],
    }
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(prompts)


def import_prompts(service: PromptService, path) -> ImportResult:
    path = Path(path)
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValidationError("That file is too large to be a PromptVault export.")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValidationError("That file is not valid JSON.")
    if isinstance(data, list):                    # tolerate a bare list of prompts
        data = {"prompts": data}
    if not isinstance(data, dict) or not isinstance(data.get("prompts"), list):
        raise ValidationError("That file does not look like a PromptVault export.")
    if len(data["prompts"]) > MAX_PROMPTS:
        raise ValidationError("That file contains too many prompts.")

    result = ImportResult()
    for name in data.get("categories", []) if isinstance(data.get("categories"), list) else []:
        if isinstance(name, str) and name.strip():
            try:
                service.get_or_create_category(name)
            except ValidationError:
                pass

    for index, item in enumerate(data["prompts"], start=1):
        label = f"Prompt #{index}"
        if not isinstance(item, dict):
            result.invalid.append(f"{label}: not an object")
            continue
        title, content = item.get("title"), item.get("content")
        if not isinstance(title, str) or not isinstance(content, str):
            result.invalid.append(f"{label}: title and content must be text")
            continue
        label = f"Prompt #{index} ({title[:30]})"
        try:
            if service.find_duplicate(title, content):
                result.skipped_duplicates += 1
                continue
            category = item.get("category")
            category_id = service.get_or_create_category(category) if isinstance(category, str) and category.strip() else None
            description = item.get("description") if isinstance(item.get("description"), str) else ""
            tags = item.get("tags") if isinstance(item.get("tags"), (list, str)) else []
            service.add_prompt(
                title, content, description, category_id, tags, bool(item.get("is_favorite", False)),
                _valid_timestamp(item.get("created_at")), _valid_timestamp(item.get("updated_at")),
            )
            result.imported += 1
        except ValidationError as exc:
            result.invalid.append(f"{label}: {exc}")
    return result
