"""Clipboard access: pyperclip first, Tk clipboard as a fallback."""
try:
    import pyperclip
except Exception:  # pragma: no cover - pyperclip missing
    pyperclip = None


def copy_text(text: str, widget=None) -> bool:
    if pyperclip is not None:
        try:
            pyperclip.copy(text)
            return True
        except Exception:
            pass
    if widget is not None:
        try:
            widget.clipboard_clear()
            widget.clipboard_append(text)
            widget.update()
            return True
        except Exception:
            pass
    return False
