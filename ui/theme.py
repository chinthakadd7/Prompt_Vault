"""Colors, fonts and small helpers shared by all screens."""
import customtkinter as ctk

ACCENT = ("#6366F1", "#818CF8")
ACCENT_HOVER = ("#5457D8", "#727AE8")
CARD = ("#FFFFFF", "#1C2029")
CARD_BORDER = ("#E2E8F0", "#303642")
PAGE_BG = ("#F8FAFC", "#111318")
SIDEBAR_BG = ("#FFFFFF", "#171A21")
MUTED = ("#64748B", "#9CA3AF")
TEXT = ("#1E293B", "#E5E7EB")
DANGER = ("#DC2626", "#EF4444")
DANGER_HOVER = ("#B91C1C", "#DC3A3A")
SUCCESS = ("#16A34A", "#22C55E")
GOLD = ("#EAB308", "#FACC15")
BADGE_BG = ("#EEF2FF", "#292F47")
SUBTLE_BTN = ("#F1F5F9", "#252A35")
SUBTLE_BTN_HOVER = ("#E2E8F0", "#303642")
FONT_FAMILY = "Segoe UI"


def font(size: int = 13, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight="bold" if bold else "normal")


def primary_button(master, text, command, width=140, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width, height=34, corner_radius=7,
                         fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color="#FFFFFF",
                         border_width=0, font=font(13, True), **kw)


def subtle_button(master, text, command, width=110, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width, height=34, corner_radius=7,
                         fg_color=CARD, hover_color=SUBTLE_BTN_HOVER, text_color=TEXT,
                         border_width=1, border_color=CARD_BORDER, font=font(13), **kw)


def danger_button(master, text, command, width=100, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width, height=34, corner_radius=7,
                         fg_color=DANGER, hover_color=DANGER_HOVER, text_color="#FFFFFF",
                         border_width=0, font=font(13, True), **kw)


def bind_click(widget, callback) -> None:
    """Make a whole card clickable (buttons keep their own behaviour)."""
    if isinstance(widget, ctk.CTkButton):
        return
    widget.bind("<Button-1>", lambda _e: callback(), add="+")
    for child in widget.winfo_children():
        bind_click(child, callback)


_OPTION_STYLE = dict(fg_color=CARD, button_color=SUBTLE_BTN, button_hover_color=SUBTLE_BTN_HOVER, text_color=TEXT,
                     dropdown_fg_color=CARD, dropdown_text_color=TEXT, dropdown_hover_color=SUBTLE_BTN_HOVER,
                     corner_radius=7)


def option_menu(master, **kw):
    opts = dict(_OPTION_STYLE)
    opts.update(kw)
    return ctk.CTkOptionMenu(master, **opts)
