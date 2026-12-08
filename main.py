"""PromptVault - offline prompt manager. Run with:  python main.py"""
import sys
import traceback
from tkinter import Tk, messagebox


def main() -> int:
    try:
        import customtkinter as ctk
        from database.db_manager import Database
        from services.prompt_service import PromptService
        from ui.main_window import MainWindow

        ctk.set_default_color_theme("blue")
        service = PromptService(Database())
        MainWindow(service).mainloop()
        return 0
    except Exception:
        root = Tk()
        root.withdraw()
        messagebox.showerror("PromptVault could not start", traceback.format_exc()[-1500:])
        root.destroy()
        return 1


if __name__ == "__main__":
    sys.exit(main())
