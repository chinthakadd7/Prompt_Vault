"""Card list used by All Prompts, Favorites, Recently Used and a single category."""
import customtkinter as ctk

from services.prompt_service import SORTS
from ui import theme
from ui.widgets import PromptCard

MAX_CARDS = 100
ALL_CATEGORIES = "All categories"


class PromptListPage(ctk.CTkFrame):
    def __init__(self, master, app, mode="all", category_id=None):
        super().__init__(master, fg_color="transparent")
        self.app, self.mode, self.category_id = app, mode, category_id
        self.categories = {c.name: c.id for c in app.service.list_categories()}

        titles = {"all": "All Prompts", "favorites": "Favorites", "recent": "Recently Used"}
        if mode == "category":
            names = {v: k for k, v in self.categories.items()}
            title = names.get(category_id, "Category")
        else:
            title = titles[mode]

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(6, 4))
        ctk.CTkLabel(header, text=title, font=theme.font(24, True), text_color=theme.TEXT).pack(side="left")
        theme.primary_button(header, "+  New Prompt", self._new, width=130).pack(side="right")

        self.summary = ctk.CTkLabel(self, text="", font=theme.font(12), text_color=theme.MUTED, anchor="w")
        self.summary.pack(fill="x", pady=(0, 8))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        self.sort_var = ctk.StringVar(value=app.service.get_setting("default_sort", "Recently updated"))
        self.category_var = ctk.StringVar(value=ALL_CATEGORIES)
        self.fav_var = ctk.BooleanVar(value=False)
        if mode != "recent":
            ctk.CTkLabel(bar, text="Sort", font=theme.font(12), text_color=theme.MUTED).pack(side="left", padx=(0, 6))
            theme.option_menu(bar, values=list(SORTS), variable=self.sort_var, width=170, height=32,
                              command=lambda _v: self.refresh()).pack(side="left", padx=(0, 16))
        if mode in ("all", "favorites"):
            ctk.CTkLabel(bar, text="Category", font=theme.font(12), text_color=theme.MUTED).pack(side="left", padx=(0, 6))
            theme.option_menu(bar, values=[ALL_CATEGORIES] + list(self.categories), variable=self.category_var,
                              width=200, height=32, command=lambda _v: self.refresh()).pack(side="left", padx=(0, 16))
        if mode == "all":
            ctk.CTkSwitch(bar, text="Favorites only", variable=self.fav_var, command=self.refresh,
                          font=theme.font(12)).pack(side="left")

        self.view_var = ctk.StringVar(value="List")
        ctk.CTkSegmentedButton(bar, values=["List", "Grid"], variable=self.view_var,
                               command=lambda _v: self.refresh(), width=126, height=32).pack(side="right")

        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def _new(self):
        self.app.open_editor(None, default_category_id=self.category_id if self.mode == "category" else None)

    def refresh(self):
        try:
            category_id = self.category_id if self.mode == "category" else self.categories.get(self.category_var.get())
            prompts = self.app.service.list_prompts(
                search=self.app.search_text, category_id=category_id,
                favorites_only=self.mode == "favorites" or self.fav_var.get(),
                recently_used=self.mode == "recent", sort=self.sort_var.get(),
                limit=MAX_CARDS + 1)
        except Exception as exc:
            self.app.report_error(exc)
            return

        for child in self.body.winfo_children():
            child.destroy()

        shown = prompts[:MAX_CARDS]
        favs = sum(1 for p in shown if p.is_favorite)
        text = f"{len(shown)}{'+' if len(prompts) > MAX_CARDS else ''} prompt{'s' if len(shown) != 1 else ''}  ·  {favs} favorite{'s' if favs != 1 else ''}"
        if self.app.search_text:
            text += f"  ·  matching “{self.app.search_text}”"
        self.summary.configure(text=text)

        if not shown:
            messages = {
                "favorites": "No favorites yet. Tap the ☆ on any prompt to pin it here.",
                "recent": "Prompts you copy will show up here.",
            }
            msg = "No prompts match your search." if self.app.search_text else messages.get(
                self.mode, "No prompts here yet. Click “Add New Prompt” to create one.")
            ctk.CTkLabel(self.body, text=msg, font=theme.font(14), text_color=theme.MUTED).pack(pady=50)
            return
        on_changed = self.refresh if self.mode == "favorites" else None
        grid = self.view_var.get() == "Grid"
        for index, prompt in enumerate(shown):
            card = PromptCard(self.body, self.app, prompt, compact=False, on_changed=on_changed)
            if grid:
                row, column = divmod(index, 2)
                self.body.columnconfigure(column, weight=1, uniform="prompt-grid")
                card.grid(row=row, column=column, sticky="ew", padx=(0 if column == 0 else 6, 6 if column == 0 else 0), pady=5)
            else:
                card.pack(fill="x", pady=4, padx=(0, 6))
        if len(prompts) > MAX_CARDS:
            ctk.CTkLabel(self.body, text=f"Showing the first {MAX_CARDS}. Use search to narrow the list.",
                         font=theme.font(12), text_color=theme.MUTED).pack(pady=10)
