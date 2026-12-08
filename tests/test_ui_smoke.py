"""Drives the real UI. Skipped automatically when no display / tkinter is available."""
import os
import sys

import pytest

tk = pytest.importorskip("tkinter")
ctk = pytest.importorskip("customtkinter")

try:
    _probe = tk.Tcl()
    _probe.eval("package require Tk")
    root = tk.Tk()
    root.destroy()
except Exception:  # no display (e.g. headless CI)
    pytest.skip("no display available", allow_module_level=True)

from services.prompt_service import PromptService  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402


@pytest.fixture
def app(service, monkeypatch):
    from tkinter import messagebox
    shown = []
    monkeypatch.setattr(messagebox, "showwarning", lambda *a, **k: shown.append(a[1]))
    monkeypatch.setattr(messagebox, "showerror", lambda *a, **k: shown.append(a[1]))
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)
    window = MainWindow(service)
    window.shown_messages = shown
    window.update()
    yield window
    window.destroy()


def fill_editor(editor, title, content, tags="", desc=""):
    editor.title_entry.insert(0, title)
    editor.tags_entry.insert(0, tags)
    editor.desc_entry.insert(0, desc)
    editor.content_box.insert("1.0", content)


def test_every_page_builds(app):
    for page in ["all", "favorites", "categories", "recent", "settings", "dashboard"]:
        app.nav_click(page)
        app.update()
    assert app.shown_messages == []


def test_create_edit_search_favorite_delete(app, service):
    app.open_editor(None)
    app.update()
    app.view.save()                                    # empty form -> validation message, nothing saved
    assert app.shown_messages and service.list_prompts() == []

    fill_editor(app.view, "Code reviewer", "Review {LANG} code", tags="python,review")
    app.view.save()
    app.update()
    saved = service.list_prompts()
    assert len(saved) == 1 and saved[0].tags == ["python", "review"]
    assert app.page == "editor" and app.view.prompt.id == saved[0].id

    app.view.title_entry.delete(0, "end")
    app.view.title_entry.insert(0, "Code reviewer v2")
    app.view.save()
    assert service.list_prompts()[0].title == "Code reviewer v2"

    app.view.toggle_favorite()
    assert service.list_prompts(favorites_only=True)

    app.nav_click("all")
    app.on_search("nomatch")
    app.update()
    assert "No prompts match" in app.view.body.winfo_children()[0].cget("text")
    app.on_search("python")
    app.update()

    app.open_editor(saved[0].id, ("all", {}))
    app.view.delete()
    assert service.list_prompts() == []


def test_template_copy_fills_variables_and_keeps_original(app, service):
    p = service.add_prompt("T", "Act as {ROLE}. Task: {TASK}")
    app.copy_prompt(p)
    app.update()
    dialog = app.winfo_children()[-1]
    assert list(dialog.boxes) == ["ROLE", "TASK"]
    dialog.boxes["ROLE"].insert("1.0", "editor")
    dialog.boxes["TASK"].insert("1.0", "fix typos")
    dialog._copy()
    app.update()
    assert app.clipboard_get() == "Act as editor. Task: fix typos"
    assert service.get_prompt(p.id).content == "Act as {ROLE}. Task: {TASK}"
    assert service.get_prompt(p.id).last_used_at


def test_plain_prompt_copies_immediately(app, service):
    p = service.add_prompt("Plain", "Just text")
    app.copy_prompt(p)
    app.update()
    assert app.clipboard_get() == "Just text"
