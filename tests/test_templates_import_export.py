import json

import pytest

from services import template_service
from services.import_export_service import export_prompts, import_prompts
from services.prompt_service import PromptService, ValidationError
from database.db_manager import Database


def test_find_placeholders_unique_in_order():
    text = "Act as a senior {ROLE}.\nTask: {TASK}\nTech: {TECHNOLOGY}\nAgain {ROLE}"
    assert template_service.find_placeholders(text) == ["ROLE", "TASK", "TECHNOLOGY"]


def test_json_braces_are_not_placeholders():
    assert template_service.find_placeholders('Return {"a": 1} and {} and { x }') == []


def test_render_preserves_original_and_leaves_blank_values():
    template = "Hello {NAME}, task: {TASK}"
    out = template_service.render(template, {"NAME": "Ana", "TASK": "  "})
    assert out == "Hello Ana, task: {TASK}"
    assert template == "Hello {NAME}, task: {TASK}"


def test_render_does_not_reinterpret_values():
    assert template_service.render("{A}", {"A": "{B}", "B": "x"}) == "{B}"


def test_export_import_roundtrip_and_duplicates(service, tmp_path):
    cat = service.add_category("Custom")
    service.add_prompt("One", "Body one", "d", cat.id, "a,b", True)
    service.add_prompt("Two", "Body two")
    path = tmp_path / "export.json"
    assert export_prompts(service, path) == 2

    other = PromptService(Database(tmp_path / "other.db"))
    first = import_prompts(other, path)
    assert first.imported == 2 and first.skipped_duplicates == 0
    imported = {p.title: p for p in other.list_prompts()}
    assert imported["One"].is_favorite and sorted(imported["One"].tags) == ["a", "b"]
    assert imported["One"].category_name == "Custom"

    second = import_prompts(other, path)                      # re-import: nothing duplicated
    assert second.imported == 0 and second.skipped_duplicates == 2
    assert len(other.list_prompts()) == 2


def test_import_rejects_garbage_and_reports_bad_items(service, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("not json")
    with pytest.raises(ValidationError):
        import_prompts(service, bad)

    wrong = tmp_path / "wrong.json"
    wrong.write_text(json.dumps({"hello": "world"}))
    with pytest.raises(ValidationError):
        import_prompts(service, wrong)

    mixed = tmp_path / "mixed.json"
    mixed.write_text(json.dumps({"prompts": [
        {"title": "Good", "content": "ok"},
        {"title": "", "content": "no title"},
        {"title": 5, "content": "bad type"},
        "string item",
    ]}))
    result = import_prompts(service, mixed)
    assert result.imported == 1 and len(result.invalid) == 3
    assert len(service.list_prompts()) == 1                    # existing data intact
