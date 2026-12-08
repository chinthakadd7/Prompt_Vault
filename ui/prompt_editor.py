"""Create / edit a single prompt."""
from tkinter import messagebox

import customtkinter as ctk

from models.prompt import Prompt
from services.template_service import find_placeholders
from ui import theme

UNCATEGORIZED = "Uncategorized"


class PromptEditorPage(ctk.CTkFrame):
    def __init__(self, master, app, prompt_id=None, return_to=("all", {}), default_category_id=None):
        super().__init__(master, fg_color="transparent")
        self.app, self.return_to = app, return_to
        service = app.service
        self.prompt = service.get_prompt(prompt_id) if prompt_id else None
        if prompt_id and self.prompt is None:
            app.after(100, lambda: app.toast("That prompt no longer exists", error=True))
        self.is_favorite = self.prompt.is_favorite if self.prompt else False

        categories = service.list_categories()
        self.cat_map = {c.name: c.id for c in categories}
        current_cat = UNCATEGORIZED
        wanted = self.prompt.category_id if self.prompt else default_category_id
        for c in categories:
            if c.id == wanted:
                current_cat = c.name

        # ---- top bar
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(6, 10))
        theme.subtle_button(top, "←  Back", self._back, width=90).pack(side="left")
        ctk.CTkLabel(top, text="Edit Prompt" if self.prompt else "New Prompt", font=theme.font(24, True),
                     text_color=theme.TEXT).pack(side="left", padx=16)
        if self.prompt:
            ctk.CTkLabel(top, text=f"Updated {self.prompt.updated_at[:16]}",
                         font=theme.font(11), text_color=theme.MUTED).pack(side="right")
        self._save_state = ctk.CTkLabel(top, text="", font=theme.font(11), text_color=theme.MUTED)
        self._save_state.pack(side="right", padx=12)

        # ---- buttons (packed before the form so they are always visible)
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", pady=(10, 2))
        theme.primary_button(buttons, "Save Changes", self.save, width=140).pack(side="left")
        theme.subtle_button(buttons, "Copy Prompt", self.copy, width=130).pack(side="left", padx=8)
        self.fav_btn = theme.subtle_button(buttons, "", self.toggle_favorite, width=130)
        self.fav_btn.pack(side="left")
        self._style_fav()
        if self.prompt:
            theme.danger_button(buttons, "Delete", self.delete, width=100).pack(side="right")

        # ---- form
        card = ctk.CTkFrame(self, corner_radius=8, fg_color=theme.CARD, border_width=1, border_color=theme.CARD_BORDER)
        card.pack(fill="both", expand=True)
        card.columnconfigure(1, weight=1)
        card.rowconfigure(4, weight=1)

        def label(text, row, **kw):
            ctk.CTkLabel(card, text=text, font=theme.font(12, True), text_color=theme.MUTED, anchor="nw").grid(
                row=row, column=0, sticky="nw", padx=(18, 10), pady=(12, 0), **kw)

        label("Title", 0)
        self.title_entry = ctk.CTkEntry(card, height=36, font=theme.font(14), placeholder_text="e.g. Senior code reviewer")
        self.title_entry.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=(10, 0))
        label("Category", 1)
        self.category_var = ctk.StringVar(value=current_cat)
        theme.option_menu(card, values=[UNCATEGORIZED] + list(self.cat_map), variable=self.category_var, width=240, height=34
                          ).grid(row=1, column=1, sticky="w", pady=(10, 0))
        label("Tags", 2)
        self.tags_entry = ctk.CTkEntry(card, height=36, font=theme.font(13), placeholder_text="comma separated, e.g. python, review")
        self.tags_entry.grid(row=2, column=1, sticky="ew", padx=(0, 18), pady=(10, 0))
        label("Description", 3)
        self.desc_entry = ctk.CTkEntry(card, height=36, font=theme.font(13), placeholder_text="Optional short summary")
        self.desc_entry.grid(row=3, column=1, sticky="ew", padx=(0, 18), pady=(10, 0))
        label("Prompt", 4)
        self.content_box = ctk.CTkTextbox(card, wrap="word", font=ctk.CTkFont(family="Consolas", size=13),
                                          border_width=1, border_color=theme.CARD_BORDER, undo=True)
        self.content_box.grid(row=4, column=1, sticky="nsew", padx=(0, 18), pady=(10, 0))
        self.hint = ctk.CTkLabel(card, text="", font=theme.font(11), text_color=theme.MUTED, anchor="w")
        self.hint.grid(row=5, column=1, sticky="ew", pady=(4, 12))

        if self.prompt:
            self.title_entry.insert(0, self.prompt.title)
            self.tags_entry.insert(0, ", ".join(self.prompt.tags))
            self.desc_entry.insert(0, self.prompt.description)
            self.content_box.insert("1.0", self.prompt.content)
        self._update_hint()
        self.content_box.bind("<KeyRelease>", lambda _e: self._update_hint())
        for widget in (self.title_entry, self.tags_entry, self.desc_entry, self.content_box):
            widget.bind("<Control-s>", lambda _e: self.save())
            widget.bind("<KeyRelease>", lambda _e: self._update_changed())
        self._snapshot = self._read()
        (self.title_entry if not self.prompt else self.content_box).focus_set()

    # ---------------------------------------------------------------- helpers
    def _read(self):
        return (self.title_entry.get().strip(), self.category_var.get(), self.tags_entry.get().strip(),
                self.desc_entry.get().strip(), self.content_box.get("1.0", "end-1c").strip())

    def _style_fav(self):
        self.fav_btn.configure(text="★  Favorited" if self.is_favorite else "☆  Favorite",
                               text_color=theme.GOLD if self.is_favorite else theme.TEXT)

    def _update_hint(self):
        names = find_placeholders(self.content_box.get("1.0", "end-1c"))
        self.hint.configure(
            text=(f"Template variables: {', '.join(names)}  —  a fill-in form appears when you copy."
                  if names else "Tip: use {VARIABLE} placeholders (e.g. {ROLE}, {TASK}) to create a reusable template."))

    def _update_changed(self):
        changed = self._read() != self._snapshot
        self._save_state.configure(text="Unsaved changes" if changed else "")

    def can_leave(self) -> bool:
        if self._read() == self._snapshot:
            return True
        return messagebox.askyesno("Unsaved changes", "Discard your unsaved changes?", icon="warning", parent=self.app)

    def _back(self):
        page, kwargs = self.return_to
        self.app.navigate(page, **kwargs)

    # ---------------------------------------------------------------- actions
    def save(self):
        title, category, tags, description, content = self._read()
        category_id = self.cat_map.get(category)
        try:
            if self.prompt:
                saved = self.app.service.update_prompt(self.prompt.id, title, content, description, category_id, tags)
            else:
                saved = self.app.service.add_prompt(title, content, description, category_id, tags, self.is_favorite)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self._snapshot = self._read()
        self._update_changed()
        app, return_to = self.app, self.return_to
        app.open_editor(saved.id, return_to)      # reload so timestamps and Delete button are current
        app.toast("Saved ✓")

    def copy(self):
        _title, _cat, _tags, _desc, content = self._read()
        if not content:
            self.app.toast("Nothing to copy yet", error=True)
            return
        stub = self.prompt or Prompt(id=0, title=self.title_entry.get().strip(), content=content)
        self.app.copy_unsaved(stub, content)

    def toggle_favorite(self):
        if self.prompt:
            try:
                self.is_favorite = self.app.service.toggle_favorite(self.prompt.id)
            except Exception as exc:
                self.app.report_error(exc)
                return
        else:
            self.is_favorite = not self.is_favorite
        self._style_fav()

    def delete(self):
        if not self.prompt or not self.app.confirm_delete(self.prompt.title):
            return
        try:
            self.app.service.delete_prompt(self.prompt.id)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self._snapshot = self._read()
        page, kwargs = self.return_to
        app = self.app
        app.navigate(page, **kwargs)
        app.toast("Prompt deleted")
