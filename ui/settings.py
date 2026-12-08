import os
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from database.db_manager import app_data_dir
from services.import_export_service import export_prompts, import_prompts
from services.prompt_service import SORTS
from version import __version__
from ui import theme

STARTUP_CHOICES = ["Dashboard", "All Prompts", "Favorites", "Recently Used"]


class SettingsPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app, self.service = app, app.service
        ctk.CTkLabel(self, text="Settings", font=theme.font(26, True), text_color=theme.TEXT, anchor="w").pack(fill="x", pady=(6, 12))

        # Appearance
        body = self._card("Appearance")
        theme_seg = ctk.CTkSegmentedButton(body, values=["Light", "Dark", "System"], command=self._set_theme)
        theme_seg.set(self.service.get_setting("theme", "System"))
        theme_seg.pack(anchor="w", padx=18, pady=(0, 16))

        # Behavior
        body = self._card("Default behavior")
        self._row(body, "Open on start-up").pack(anchor="w")
        startup = theme.option_menu(body, values=STARTUP_CHOICES, width=200,
                                    command=lambda v: self.service.set_setting("startup_page", v))
        startup.set(self.service.get_setting("startup_page", "Dashboard"))
        startup.pack(anchor="w", padx=18, pady=(0, 10))
        self._row(body, "Default sort order").pack(anchor="w")
        sort = theme.option_menu(body, values=list(SORTS), width=200,
                                 command=lambda v: self.service.set_setting("default_sort", v))
        sort.set(self.service.get_setting("default_sort", "Recently updated"))
        sort.pack(anchor="w", padx=18, pady=(0, 10))
        self.confirm_var = ctk.BooleanVar(value=self.service.get_setting("confirm_delete", "1") == "1")
        ctk.CTkSwitch(body, text="Ask before deleting a prompt", variable=self.confirm_var,
                      command=lambda: self.service.set_setting("confirm_delete", "1" if self.confirm_var.get() else "0")
                      ).pack(anchor="w", padx=18, pady=(0, 16))

        # Backup
        body = self._card("Backup")
        self.backup_dir = self.service.get_setting("backup_dir", str(app_data_dir() / "backups"))
        self.backup_label = ctk.CTkLabel(body, text=self.backup_dir, font=theme.font(12), text_color=theme.MUTED, anchor="w")
        self.backup_label.pack(fill="x", padx=18, pady=(0, 8))
        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(anchor="w", padx=18, pady=(0, 10))
        theme.subtle_button(buttons, "Choose folder…", self._choose_backup_dir, width=130).pack(side="left")
        theme.primary_button(buttons, "Back up now", self._backup_now, width=120).pack(side="left", padx=8)
        theme.subtle_button(buttons, "Open folder", self._open_backup_dir, width=110).pack(side="left")
        self.exit_var = ctk.BooleanVar(value=self.service.get_setting("backup_on_exit", "0") == "1")
        ctk.CTkSwitch(body, text="Create a backup when closing the app (keeps the latest 10)", variable=self.exit_var,
                      command=lambda: self.service.set_setting("backup_on_exit", "1" if self.exit_var.get() else "0")
                      ).pack(anchor="w", padx=18, pady=(0, 16))

        # Import / export
        body = self._card("Import & export")
        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(anchor="w", padx=18, pady=(0, 6))
        theme.subtle_button(buttons, "Export prompts (JSON)…", self._export, width=210).pack(side="left")
        theme.subtle_button(buttons, "Import prompts (JSON)…", self._import, width=210).pack(side="left", padx=8)
        ctk.CTkLabel(body, text="Imports skip prompts you already have (same title and content), so nothing is duplicated.",
                     font=theme.font(11), text_color=theme.MUTED, anchor="w").pack(fill="x", padx=18, pady=(0, 16))

        # About
        body = self._card("About")
        for line in (f"PromptVault {__version__}", "Offline-first: all prompts are stored only on this computer.",
                     f"Database: {self.service.db.path}"):
            ctk.CTkLabel(body, text=line, font=theme.font(12), text_color=theme.MUTED, anchor="w", justify="left",
                         wraplength=640).pack(fill="x", padx=18, pady=1)
        ctk.CTkLabel(body, text="Shortcuts: Ctrl+N new prompt · Ctrl+F search · Ctrl+S save", font=theme.font(12),
                     text_color=theme.MUTED, anchor="w").pack(fill="x", padx=18, pady=(1, 16))

    # ---------------------------------------------------------------- helpers
    def _card(self, title):
        card = ctk.CTkFrame(self, corner_radius=8, fg_color=theme.CARD, border_width=1, border_color=theme.CARD_BORDER)
        card.pack(fill="x", pady=7, padx=(0, 6))
        ctk.CTkLabel(card, text=title, font=theme.font(15, True), text_color=theme.TEXT, anchor="w").pack(
            fill="x", padx=18, pady=(14, 8))
        return card

    @staticmethod
    def _row(parent, text):
        return ctk.CTkLabel(parent, text=text, font=theme.font(12), text_color=theme.MUTED, anchor="w", padx=18)

    def _set_theme(self, value):
        ctk.set_appearance_mode(value.lower())
        self.service.set_setting("theme", value)

    def _choose_backup_dir(self):
        folder = filedialog.askdirectory(parent=self.app, title="Choose backup folder", initialdir=self.backup_dir)
        if folder:
            self.backup_dir = folder
            self.service.set_setting("backup_dir", folder)
            self.backup_label.configure(text=folder)

    def _backup_now(self):
        try:
            path = self.service.db.backup_to(self.backup_dir)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self.app.toast("Backup saved ✓")
        messagebox.showinfo("Backup complete", f"Backup saved to:\n{path}", parent=self.app)

    def _open_backup_dir(self):
        os.makedirs(self.backup_dir, exist_ok=True)
        if hasattr(os, "startfile"):
            os.startfile(self.backup_dir)  # Windows only

    def _export(self):
        path = filedialog.asksaveasfilename(
            parent=self.app, title="Export prompts", defaultextension=".json", filetypes=[("JSON", "*.json")],
            initialfile=f"PromptVault_export_{datetime.now():%Y%m%d}.json")
        if not path:
            return
        try:
            count = export_prompts(self.service, path)
        except Exception as exc:
            self.app.report_error(exc)
            return
        self.app.toast(f"Exported {count} prompt{'s' if count != 1 else ''} ✓")

    def _import(self):
        path = filedialog.askopenfilename(parent=self.app, title="Import prompts", filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            result = import_prompts(self.service, path)
        except Exception as exc:
            self.app.report_error(exc)
            return
        message = f"Imported: {result.imported}\nSkipped duplicates: {result.skipped_duplicates}\nInvalid entries: {len(result.invalid)}"
        if result.invalid:
            message += "\n\n" + "\n".join(result.invalid[:8])
        messagebox.showinfo("Import finished", message, parent=self.app)
