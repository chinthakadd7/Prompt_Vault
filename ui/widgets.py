"""Reusable pieces: prompt cards and statistic tiles."""
import customtkinter as ctk

from services.template_service import find_placeholders
from ui import theme


class StatCard(ctk.CTkFrame):
    def __init__(self, master, value, caption):
        super().__init__(master, corner_radius=8, fg_color=theme.CARD, border_width=1, border_color=theme.CARD_BORDER)
        ctk.CTkLabel(self, text=str(value), font=theme.font(24, True), text_color=theme.ACCENT).pack(
            anchor="w", padx=16, pady=(12, 0))
        ctk.CTkLabel(self, text=caption, font=theme.font(12), text_color=theme.MUTED).pack(
            anchor="w", padx=16, pady=(0, 12))


class PromptCard(ctk.CTkFrame):
    """One prompt as a rounded card. Click opens the editor; buttons favorite / copy."""

    def __init__(self, master, app, prompt, compact=False, on_changed=None):
        super().__init__(master, corner_radius=8, fg_color=theme.CARD, border_width=1, border_color=theme.CARD_BORDER)
        self.app, self.prompt, self.on_changed = app, prompt, on_changed
        self.columnconfigure(0, weight=1)

        title = prompt.title if len(prompt.title) <= 70 else prompt.title[:67] + "…"
        ctk.CTkLabel(self, text=title, font=theme.font(15, True), text_color=theme.TEXT, anchor="w").grid(
            row=0, column=0, sticky="w", padx=(16, 4), pady=(12, 0))

        self.star = ctk.CTkButton(
            self, text="★" if prompt.is_favorite else "☆", width=34, height=30, corner_radius=8,
            fg_color="transparent", hover_color=theme.SUBTLE_BTN_HOVER,
            text_color=theme.GOLD if prompt.is_favorite else theme.MUTED, font=theme.font(18), command=self._toggle_favorite)
        self.star.grid(row=0, column=1, padx=2, pady=(10, 0))
        ctk.CTkButton(self, text="Copy", width=64, height=30, corner_radius=8, fg_color=theme.ACCENT,
                      hover_color=theme.ACCENT_HOVER, font=theme.font(12, True),
                      command=lambda: app.copy_prompt(self.prompt)).grid(row=0, column=2, padx=(2, 12), pady=(10, 0))

        row = 1
        if not compact:
            preview = " ".join((prompt.description or prompt.content).split())
            if len(preview) > 170:
                preview = preview[:167] + "…"
            ctk.CTkLabel(self, text=preview, font=theme.font(12), text_color=theme.MUTED, anchor="w",
                         justify="left", wraplength=520).grid(row=1, column=0, columnspan=3, sticky="w", padx=16, pady=(2, 0))
            row = 2

        meta = ctk.CTkFrame(self, fg_color="transparent")
        meta.grid(row=row, column=0, columnspan=3, sticky="w", padx=16, pady=(6, 12))
        ctk.CTkLabel(meta, text=prompt.category_name, font=theme.font(11), text_color=theme.ACCENT,
                     fg_color=theme.BADGE_BG, corner_radius=6, padx=8, pady=1).pack(side="left")
        if find_placeholders(prompt.content):
            ctk.CTkLabel(meta, text="{ } template", font=theme.font(11), text_color=theme.MUTED).pack(side="left", padx=(8, 0))
        if not compact:
            for tag in prompt.tags[:4]:
                ctk.CTkLabel(meta, text=f"#{tag}", font=theme.font(11), text_color=theme.MUTED).pack(side="left", padx=(8, 0))
            ctk.CTkLabel(meta, text=prompt.updated_at[:10], font=theme.font(11), text_color=theme.MUTED).pack(
                side="left", padx=(12, 0))

        theme.bind_click(self, lambda: app.open_editor(self.prompt.id))

    def _toggle_favorite(self):
        try:
            is_fav = self.app.service.toggle_favorite(self.prompt.id)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self.prompt.is_favorite = is_fav
        self.star.configure(text="★" if is_fav else "☆", text_color=theme.GOLD if is_fav else theme.MUTED)
        if self.on_changed:
            self.on_changed()
