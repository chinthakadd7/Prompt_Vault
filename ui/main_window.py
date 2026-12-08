"""Main window: sidebar + swappable content pages + toasts + central copy logic."""
import sqlite3
from dataclasses import replace
from tkinter import messagebox

import customtkinter as ctk

from database.db_manager import app_data_dir, resource_path
from services.clipboard_service import copy_text
from services.prompt_service import ValidationError
from services.template_service import find_placeholders
from ui import theme
from ui.categories import CategoriesPage
from ui.dashboard import DashboardPage
from ui.prompt_editor import PromptEditorPage
from ui.prompt_list import PromptListPage
from ui.settings import SettingsPage
from ui.sidebar import Sidebar
from ui.template_dialog import TemplateDialog

LIST_PAGES = {"all", "favorites", "recent", "category"}
STARTUP_PAGES = {"Dashboard": "dashboard", "All Prompts": "all", "Favorites": "favorites", "Recently Used": "recent"}


class MainWindow(ctk.CTk):
    def __init__(self, service):
        ctk.set_appearance_mode(service.get_setting("theme", "System").lower())
        super().__init__()
        self.service = service
        self.search_text = ""
        self.view, self.page, self.page_kwargs = None, "dashboard", {}
        self._toast_job = None
        self._closing = False

        self.title("PromptVault")
        self.geometry("1280x720")
        self.minsize(960, 600)
        self.configure(fg_color=theme.PAGE_BG)
        self._set_icon()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = Sidebar(self, self)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=(22, 22), pady=(14, 14))
        self.toast_label = ctk.CTkLabel(self, text="", font=theme.font(13, True), text_color="white",
                                        corner_radius=10, padx=18, pady=8)

        self.bind("<Control-n>", lambda _e: self.open_editor(None))
        self.bind("<Control-f>", lambda _e: self.sidebar.focus_search())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.navigate(STARTUP_PAGES.get(service.get_setting("startup_page", "Dashboard"), "dashboard"))

    def _set_icon(self):
        icon = resource_path("assets/icons/promptvault.ico")
        # CustomTkinter resets the icon shortly after start-up on Windows, so apply it afterwards.
        self.after(250, lambda: self._try_icon(icon))

    def _try_icon(self, icon):
        try:
            self.iconbitmap(str(icon))
        except Exception:
            pass

    # ------------------------------------------------------------ navigation
    def navigate(self, page, **kwargs) -> bool:
        if self.view is not None and hasattr(self.view, "can_leave") and not self.view.can_leave():
            return False
        if self.view is not None:
            self.view.destroy()
        self.page, self.page_kwargs = page, kwargs
        if page == "dashboard":
            self.view = DashboardPage(self.content, self)
        elif page in LIST_PAGES:
            self.view = PromptListPage(self.content, self, mode=page, **kwargs)
        elif page == "categories":
            self.view = CategoriesPage(self.content, self)
        elif page == "settings":
            self.view = SettingsPage(self.content, self)
        elif page == "editor":
            self.view = PromptEditorPage(self.content, self, **kwargs)
        else:
            raise ValueError(f"Unknown page: {page}")
        self.view.pack(fill="both", expand=True)
        highlight = kwargs.get("return_to", (page,))[0] if page == "editor" else page
        self.sidebar.set_active("categories" if highlight == "category" else highlight)
        return True

    def nav_click(self, page):
        previous, self.search_text = self.search_text, ""
        if self.navigate(page):
            self.sidebar.clear_search()
        else:
            self.search_text = previous

    def open_editor(self, prompt_id=None, return_to=None, default_category_id=None):
        if return_to is None:
            return_to = (self.page, self.page_kwargs) if self.page != "editor" else ("all", {})
        self.navigate("editor", prompt_id=prompt_id, return_to=return_to, default_category_id=default_category_id)

    def on_search(self, text):
        self.search_text = text.strip()
        if self.page in LIST_PAGES:
            self.view.refresh()
        elif self.search_text:
            self.navigate("all")

    # ---------------------------------------------------------------- feedback
    def toast(self, message, error=False):
        self.toast_label.configure(text=message, fg_color=theme.DANGER if error else theme.SUCCESS)
        self.toast_label.place(relx=0.58, rely=0.96, anchor="s")
        self.toast_label.lift()
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(2200, self.toast_label.place_forget)

    def report_error(self, exc):
        if isinstance(exc, ValidationError):
            messagebox.showwarning("PromptVault", str(exc), parent=self)
        elif isinstance(exc, sqlite3.Error):
            messagebox.showerror("PromptVault", f"A database error occurred:\n{exc}", parent=self)
        else:
            messagebox.showerror("PromptVault", f"Something went wrong:\n{exc}", parent=self)

    def confirm_delete(self, title) -> bool:
        if self.service.get_setting("confirm_delete", "1") != "1":
            return True
        return messagebox.askyesno("Delete prompt", f"Delete “{title}”? This cannot be undone.", icon="warning", parent=self)

    # --------------------------------------------------------------- clipboard
    def copy_prompt(self, prompt):
        """Copy a prompt; templates with {VARIABLES} open the fill-in dialog first."""
        if find_placeholders(prompt.content):
            TemplateDialog(self, prompt)
        else:
            self.finish_copy(prompt, prompt.content)

    def finish_copy(self, prompt, text):
        if not copy_text(text, self):
            self.toast("Could not access the clipboard", error=True)
            return
        if prompt.id:
            try:
                self.service.mark_used(prompt.id)
            except Exception as exc:
                self.report_error(exc)
        self.toast("Copied to clipboard ✓")

    def copy_unsaved(self, prompt, content):
        self.copy_prompt(replace(prompt, content=content))

    # ----------------------------------------------------------------- closing
    def on_close(self):
        if self._closing:
            return
        if self.view is not None and hasattr(self.view, "can_leave") and not self.view.can_leave():
            return
        self._closing = True
        try:
            if self.service.get_setting("backup_on_exit", "0") == "1":
                folder = self.service.get_setting("backup_dir", str(app_data_dir() / "backups"))
                self.service.db.backup_to(folder)
        except Exception:
            pass
        finally:
            self.service.db.close()
        self.destroy()
