import customtkinter as ctk

from version import __version__
from ui import theme

NAV_ITEMS = [
    ("dashboard", "Dashboard"),
    ("all", "All Prompts"),
    ("favorites", "Favorites"),
    ("recent", "Recently Used"),
]


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, width=228, corner_radius=0, fg_color=theme.SIDEBAR_BG,
                         border_width=1, border_color=theme.CARD_BORDER)
        self.pack_propagate(False)
        self.app, self._search_job, self.buttons = app, None, {}

        logo = ctk.CTkFrame(self, fg_color="transparent")
        logo.pack(fill="x", padx=16, pady=(18, 14))
        ctk.CTkLabel(logo, text="◆", font=theme.font(20, True), text_color=theme.ACCENT).pack(side="left")
        ctk.CTkLabel(logo, text="PromptVault", font=theme.font(17, True), text_color=theme.TEXT).pack(side="left", padx=(8, 0))

        self.search = ctk.CTkEntry(self, placeholder_text="Search prompts", height=34, corner_radius=7,
                                   border_width=1, border_color=theme.CARD_BORDER, font=theme.font(13))
        self.search.pack(fill="x", padx=12, pady=(0, 12))
        self.search.bind("<KeyRelease>", self._on_key)

        for key, label in NAV_ITEMS:
            btn = ctk.CTkButton(self, text=label, anchor="w", height=36, corner_radius=7, font=theme.font(13),
                                fg_color="transparent", hover_color=theme.SUBTLE_BTN_HOVER, text_color=theme.TEXT,
                                command=lambda k=key: app.nav_click(k))
            btn.pack(fill="x", padx=8, pady=1)
            self.buttons[key] = btn

        ctk.CTkLabel(self, text="CATEGORIES", font=theme.font(10, True), text_color=theme.MUTED,
                     anchor="w").pack(fill="x", padx=16, pady=(16, 4))

        try:
            categories = app.service.list_categories()
        except Exception:
            categories = []
        for category in categories[:8]:
            key = f"category:{category.id}"
            btn = ctk.CTkButton(self, text=category.name, anchor="w", height=32, corner_radius=7,
                                font=theme.font(12), fg_color="transparent",
                                hover_color=theme.SUBTLE_BTN_HOVER, text_color=theme.TEXT,
                                command=lambda c=category: app.navigate("category", category_id=c.id))
            btn.pack(fill="x", padx=8, pady=1)
            self.buttons[key] = btn

        ctk.CTkLabel(self, text="WORKSPACE", font=theme.font(10, True), text_color=theme.MUTED,
                     anchor="w").pack(fill="x", padx=16, pady=(16, 4))
        for key, label in (("categories", "Manage Categories"), ("settings", "Settings")):
            btn = ctk.CTkButton(self, text=label, anchor="w", height=36, corner_radius=7, font=theme.font(13),
                                fg_color="transparent", hover_color=theme.SUBTLE_BTN_HOVER, text_color=theme.TEXT,
                                command=lambda k=key: app.nav_click(k))
            btn.pack(fill="x", padx=8, pady=1)
            self.buttons[key] = btn

        ctk.CTkLabel(self, text=f"v{__version__}  ·  Offline", font=theme.font(10),
                     text_color=theme.MUTED).pack(side="bottom", pady=12)

    def set_active(self, key):
        for name, btn in self.buttons.items():
            btn.configure(fg_color=theme.BADGE_BG if name == key else "transparent",
                          text_color=theme.ACCENT if name == key else theme.TEXT)

    def clear_search(self):
        self.search.delete(0, "end")

    def focus_search(self):
        self.search.focus_set()

    def _on_key(self, _event):
        if self._search_job:
            self.after_cancel(self._search_job)
        self._search_job = self.after(250, lambda: self.app.on_search(self.search.get()))
