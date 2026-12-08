import pytest

from services.prompt_service import PromptService, ValidationError


def test_create_and_read(service):
    cat = service.list_categories()[0]
    p = service.add_prompt("Title", "Body", "Desc", cat.id, "python, #AI, python", True)
    assert p.id and p.title == "Title" and p.is_favorite
    assert sorted(p.tags) == ["AI", "python"]
    assert p.created_at and p.updated_at and p.category_name == cat.name


@pytest.mark.parametrize("title,content", [("", "x"), ("  ", "x"), ("t", ""), ("t", "   ")])
def test_rejects_empty_title_or_content(service, title, content):
    with pytest.raises(ValidationError):
        service.add_prompt(title, content)


def test_update_changes_fields_and_tags(service):
    p = service.add_prompt("A", "B", tags="one,two")
    u = service.update_prompt(p.id, "A2", "B2", "d", None, "two,three")
    assert (u.title, u.content) == ("A2", "B2")
    assert sorted(u.tags) == ["three", "two"]
    assert u.updated_at >= p.updated_at


def test_delete_removes_prompt_and_orphan_tags(service):
    p = service.add_prompt("A", "B", tags="solo")
    service.delete_prompt(p.id)
    assert service.get_prompt(p.id) is None
    assert service.db.conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0] == 0


def test_search_title_content_category_tags(service):
    cats = {c.name: c.id for c in service.list_categories()}
    service.add_prompt("Refactor helper", "clean up legacy code", category_id=cats["Research"], tags="python")
    service.add_prompt("Email writer", "draft a polite email", category_id=cats["Business"])
    assert [p.title for p in service.list_prompts(search="refactor")] == ["Refactor helper"]
    assert [p.title for p in service.list_prompts(search="polite")] == ["Email writer"]
    assert [p.title for p in service.list_prompts(search="business")] == ["Email writer"]
    assert [p.title for p in service.list_prompts(search="python")] == ["Refactor helper"]
    assert service.list_prompts(search="python email") == []          # all terms must match


def test_search_treats_wildcards_literally(service):
    service.add_prompt("100% sure", "x")
    service.add_prompt("plain", "y")
    assert [p.title for p in service.list_prompts(search="%")] == ["100% sure"]
    assert service.list_prompts(search="'; DROP TABLE prompts; --") == []
    assert len(service.list_prompts()) == 2


def test_favorites_and_toggle(service):
    a = service.add_prompt("A", "x")
    service.add_prompt("B", "y")
    assert service.toggle_favorite(a.id) is True
    assert [p.title for p in service.list_prompts(favorites_only=True)] == ["A"]
    assert service.toggle_favorite(a.id) is False


def test_sorting(service):
    service.add_prompt("banana", "x", created_at="2024-01-01 00:00:00")
    service.add_prompt("Apple", "x", created_at="2025-01-01 00:00:00")
    assert [p.title for p in service.list_prompts(sort="Alphabetical")] == ["Apple", "banana"]
    assert [p.title for p in service.list_prompts(sort="Recently created")] == ["Apple", "banana"]


def test_recently_used(service):
    a = service.add_prompt("A", "x")
    service.add_prompt("B", "y")
    assert service.list_prompts(recently_used=True) == []
    service.mark_used(a.id)
    assert [p.title for p in service.list_prompts(recently_used=True)] == ["A"]


def test_category_crud(service):
    cat = service.add_category("Custom")
    with pytest.raises(ValidationError):
        service.add_category("custom")                                # case-insensitive duplicate
    service.rename_category(cat.id, "Renamed")
    p = service.add_prompt("A", "x", category_id=cat.id)
    assert service.get_prompt(p.id).category_name == "Renamed"
    service.delete_category(cat.id)
    kept = service.get_prompt(p.id)
    assert kept is not None and kept.category_name == "Uncategorized"


def test_settings_roundtrip(service):
    assert service.get_setting("theme", "Dark") == "Dark"
    service.set_setting("theme", "Light")
    service.set_setting("theme", "System")
    assert service.get_setting("theme") == "System"


def test_stats(service):
    a = service.add_prompt("A", "x", is_favorite=True)
    service.mark_used(a.id)
    s = service.stats()
    assert s["total"] == 1 and s["favorites"] == 1 and s["used_week"] == 1 and s["categories"] == 7
