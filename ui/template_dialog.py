"""Fill-in form for prompts that contain {PLACEHOLDER} variables."""
import customtkinter as ctk

from services.template_service import find_placeholders, render
from ui import theme


class TemplateDialog(ctk.CTkToplevel):
    def __init__(self, app, prompt):
        super().__init__(app)
        self.app, self.prompt = app, prompt
        self.names = find_placeholders(prompt.content)
        self.boxes = {}

        self.title(f"Use template – {prompt.title}")
        self.minsize(620, 560)
        width, height = 760, 720
        x = app.winfo_rootx() + max(0, (app.winfo_width() - width) // 2)
        y = app.winfo_rooty() + max(0, (app.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.transient(app)
        self.configure(fg_color=theme.PAGE_BG)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=3)
        self.rowconfigure(3, weight=2)

        ctk.CTkLabel(self, text="Fill in the variables", font=theme.font(20, True), text_color=theme.TEXT, anchor="w"
                     ).grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 6))

        fields = ctk.CTkScrollableFrame(self, fg_color="transparent")
        fields.grid(row=1, column=0, sticky="nsew", padx=14)
        fields.columnconfigure(0, weight=1)
        for i, name in enumerate(self.names):
            ctk.CTkLabel(fields, text=name, font=theme.font(12, True), text_color=theme.MUTED, anchor="w"
                         ).grid(row=i * 2, column=0, sticky="w", padx=6, pady=(8, 2))
            box = ctk.CTkTextbox(fields, height=58, wrap="word", font=theme.font(13), border_width=1,
                                 border_color=theme.CARD_BORDER)
            box.grid(row=i * 2 + 1, column=0, sticky="ew", padx=6)
            box.bind("<KeyRelease>", self._update_preview)
            box.bind("<Tab>", self._focus_next)
            self.boxes[name] = box

        ctk.CTkLabel(self, text="Preview (your saved template is not changed)", font=theme.font(12, True),
                     text_color=theme.MUTED, anchor="w").grid(row=2, column=0, sticky="ew", padx=20, pady=(10, 4))
        self.preview = ctk.CTkTextbox(self, wrap="word", font=ctk.CTkFont(family="Consolas", size=12),
                                      border_width=1, border_color=theme.CARD_BORDER)
        self.preview.grid(row=3, column=0, sticky="nsew", padx=20)

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew", padx=20, pady=14)
        self.status = ctk.CTkLabel(footer, text="", font=theme.font(11), text_color=theme.MUTED)
        self.status.pack(side="left")
        theme.primary_button(footer, "Copy Completed Prompt", self._copy, width=210).pack(side="right")
        theme.subtle_button(footer, "Cancel", self.destroy, width=90).pack(side="right", padx=8)

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Control-Return>", lambda _e: self._copy())
        self._update_preview()
        self.after(200, self._take_focus)

    def _take_focus(self):
        try:
            self.lift()
            self.grab_set()
            self.focus_force()
            next(iter(self.boxes.values())).focus_set()
        except Exception:
            pass

    @staticmethod
    def _focus_next(event):
        event.widget.tk_focusNext().focus()
        return "break"

    def _values(self):
        return {name: box.get("1.0", "end-1c") for name, box in self.boxes.items()}

    def _update_preview(self, _event=None):
        values = self._values()
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", render(self.prompt.content, values))
        self.preview.configure(state="disabled")
        blank = [n for n, v in values.items() if not v.strip()]
        self.status.configure(text=f"{len(blank)} blank — left as {{NAME}} in the copied text" if blank else "All variables filled ✓")

    def _copy(self):
        text = render(self.prompt.content, self._values())
        app, prompt = self.app, self.prompt
        self.destroy()
        app.finish_copy(prompt, text)
