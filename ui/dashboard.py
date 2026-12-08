import customtkinter as ctk

from ui import theme
from ui.widgets import PromptCard, StatCard


class DashboardPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        service = app.service
        stats = service.stats()

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(6, 14))
        ctk.CTkLabel(header, text="Dashboard", font=theme.font(26, True), text_color=theme.TEXT).pack(side="left")
        theme.primary_button(header, "+  Add New Prompt", lambda: app.open_editor(None), width=170).pack(side="right")

        tiles = ctk.CTkFrame(self, fg_color="transparent")
        tiles.pack(fill="x")
        for i, (value, caption) in enumerate([
            (stats["total"], "Total prompts"), (stats["favorites"], "Favorites"),
            (stats["used_week"], "Used in 7 days"),
        ]):
            tiles.columnconfigure(i, weight=1, uniform="stat")
            StatCard(tiles, value, caption).grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))

        if stats["total"] == 0:
            empty = ctk.CTkFrame(self, corner_radius=8, fg_color=theme.CARD, border_width=1, border_color=theme.CARD_BORDER)
            empty.pack(fill="x", pady=24)
            ctk.CTkLabel(empty, text="Welcome to PromptVault", font=theme.font(20, True), text_color=theme.TEXT).pack(pady=(28, 4))
            ctk.CTkLabel(empty, text="Save your best AI prompts, find them instantly, and reuse them with variables like {TOPIC}.",
                         font=theme.font(13), text_color=theme.MUTED, wraplength=520).pack(pady=(0, 16))
            theme.primary_button(empty, "Create your first prompt", lambda: app.open_editor(None), width=220).pack(pady=(0, 28))
            return

        columns = ctk.CTkFrame(self, fg_color="transparent")
        columns.pack(fill="x", pady=(18, 0))
        columns.columnconfigure((0, 1), weight=1, uniform="col")
        self._section(columns, 0, "Recently used", service.list_prompts(recently_used=True, limit=5), "Nothing copied yet.")
        self._section(columns, 1, "Recently updated", service.list_prompts(sort="Recently updated", limit=5), "No prompts yet.")

    def _section(self, parent, column, title, prompts, empty_text):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=column, sticky="new", padx=(0 if column == 0 else 8, 0 if column == 1 else 8))
        ctk.CTkLabel(box, text=title, font=theme.font(16, True), text_color=theme.TEXT, anchor="w").pack(fill="x", pady=(0, 8))
        if not prompts:
            ctk.CTkLabel(box, text=empty_text, font=theme.font(12), text_color=theme.MUTED, anchor="w").pack(fill="x")
        for prompt in prompts:
            PromptCard(box, self.app, prompt, compact=True).pack(fill="x", pady=4)
