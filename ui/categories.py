from tkinter import messagebox

import customtkinter as ctk

from ui import theme


class CategoriesPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        ctk.CTkLabel(self, text="Categories", font=theme.font(26, True), text_color=theme.TEXT, anchor="w").pack(fill="x", pady=(6, 4))
        ctk.CTkLabel(self, text="Organize your prompts. Deleting a category keeps its prompts (they become Uncategorized).",
                     font=theme.font(12), text_color=theme.MUTED, anchor="w").pack(fill="x", pady=(0, 12))

        add_row = ctk.CTkFrame(self, fg_color="transparent")
        add_row.pack(fill="x", pady=(0, 10))
        self.new_entry = ctk.CTkEntry(add_row, placeholder_text="New category name", height=38, width=300, font=theme.font(13))
        self.new_entry.pack(side="left")
        self.new_entry.bind("<Return>", lambda _e: self._add())
        theme.primary_button(add_row, "+  Add Category", self._add, width=150).pack(side="left", padx=10)

        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        for child in self.body.winfo_children():
            child.destroy()
        try:
            categories = self.app.service.list_categories()
        except Exception as exc:
            self.app.report_error(exc)
            return
        if not categories:
            ctk.CTkLabel(self.body, text="No categories yet. Add one above.", font=theme.font(13),
                         text_color=theme.MUTED).pack(pady=40)
        for cat in categories:
            row = ctk.CTkFrame(self.body, corner_radius=8, fg_color=theme.CARD, border_width=1, border_color=theme.CARD_BORDER)
            row.pack(fill="x", pady=4, padx=(0, 6))
            ctk.CTkLabel(row, text=cat.name, font=theme.font(14, True), text_color=theme.TEXT, anchor="w"
                         ).pack(side="left", padx=16, pady=14)
            ctk.CTkLabel(row, text=f"{cat.prompt_count} prompt{'s' if cat.prompt_count != 1 else ''}",
                         font=theme.font(12), text_color=theme.MUTED).pack(side="left")
            ctk.CTkButton(row, text="Delete", width=70, height=30, fg_color="transparent", hover_color=theme.SUBTLE_BTN_HOVER,
                          text_color=theme.DANGER, command=lambda c=cat: self._delete(c)).pack(side="right", padx=(0, 10))
            ctk.CTkButton(row, text="Rename", width=70, height=30, fg_color="transparent", hover_color=theme.SUBTLE_BTN_HOVER,
                          text_color=theme.TEXT, command=lambda c=cat: self._rename(c)).pack(side="right")
            ctk.CTkButton(row, text="View prompts", width=100, height=30, fg_color=theme.BADGE_BG, hover_color=theme.SUBTLE_BTN_HOVER,
                          text_color=theme.ACCENT, command=lambda c=cat: self.app.navigate("category", category_id=c.id)
                          ).pack(side="right", padx=6)

    def _add(self):
        try:
            self.app.service.add_category(self.new_entry.get())
        except Exception as exc:
            self.app.report_error(exc)
            return
        self.new_entry.delete(0, "end")
        self.refresh()
        self.app.toast("Category added ✓")

    def _rename(self, cat):
        dialog = ctk.CTkInputDialog(text=f"New name for “{cat.name}”:", title="Rename category")
        value = dialog.get_input()
        if value is None:
            return
        try:
            self.app.service.rename_category(cat.id, value)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self.refresh()
        self.app.toast("Category renamed ✓")

    def _delete(self, cat):
        extra = f" Its {cat.prompt_count} prompt(s) will be kept as Uncategorized." if cat.prompt_count else ""
        if not messagebox.askyesno("Delete category", f"Delete the category “{cat.name}”?{extra}", icon="warning", parent=self.app):
            return
        try:
            self.app.service.delete_category(cat.id)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self.refresh()
        self.app.toast("Category deleted")
