# PromptVault

A lightweight, offline Windows app for saving, organizing, searching and reusing AI prompts.
Python 3.11 · CustomTkinter · SQLite · Pyperclip · PyInstaller. No internet access, no accounts, no telemetry.

## Features
- Create, edit, delete prompts (title, category, tags, description, content; timestamps are automatic)
- Dashboard, All Prompts, Favorites, Categories, Recently Used, Settings
- Search title, content, description, category and tags (all words must match); sort by updated / created / A–Z
- One-click copy with a confirmation toast
- **Templates**: write `{ROLE}`, `{TASK}` … in a prompt. On copy, a form appears, you fill the values, and the finished prompt is copied. The saved template is never changed.
- Categories: 7 defaults, add / rename / delete your own (deleting keeps the prompts as "Uncategorized")
- JSON export / import (validated, duplicates skipped), manual backups, optional backup on exit
- Light / Dark / System theme

Shortcuts: `Ctrl+N` new prompt · `Ctrl+F` search · `Ctrl+S` save (in the editor)

## Run from source
```
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Tests
```
pip install -r requirements-dev.txt
python -m pytest -q
```
Database, service, import/export and template tests run anywhere. `tests/test_ui_smoke.py` drives the real UI and is skipped automatically when no display is available.

## Build PromptVault.exe
Double-click or run `build.bat`. It creates a virtual environment, installs dependencies, generates the icon,
runs the tests and produces `dist\PromptVault.exe` (about 15–25 MB, no Python needed on the target PC).

Manual command:
```
pyinstaller --noconfirm --clean --onefile --windowed --name PromptVault ^
  --icon assets\icons\promptvault.ico --add-data "database\schema.sql;database" ^
  --add-data "assets;assets" --collect-all customtkinter main.py
```
Tips
- `--onefile` unpacks to a temp folder on every start (2–4 s) and is sometimes flagged by antivirus. Use `--onedir` instead for faster start-up, and sign the exe with a code-signing certificate to avoid SmartScreen warnings.
- Your data is **not** inside the exe, so updating or replacing `PromptVault.exe` never touches your prompts.

## Where is my data?
`%APPDATA%\PromptVault\promptvault.db` (SQLite). Default backups go to `%APPDATA%\PromptVault\backups`.
To move to another PC: export JSON in Settings, then import it there (or copy the `.db` file).

## Security notes
- Fully offline; all SQL is parameterized; imported files are validated (size, structure, field types); prompt text is only ever shown as plain text.
- The database file is **not encrypted**. Anyone with access to your Windows account can read it. Use BitLocker / a Windows password, and don't store secrets (API keys, passwords) in prompts.
- Clipboard contents may appear in Windows clipboard history (Win+V).

## Project layout
```
main.py                     entry point
version.py
database/  schema.sql, db_manager.py      schema, connection, backups, data paths
models/    prompt.py, category.py
services/  prompt_service.py              CRUD, search, categories, settings, stats
           template_service.py            {VARIABLE} detection + rendering
           import_export_service.py       JSON import/export
           clipboard_service.py           pyperclip with Tk fallback
ui/        main_window, sidebar, dashboard, prompt_list, prompt_editor,
           template_dialog, categories, settings, widgets, theme
assets/icons/              app icon (regenerate with tools/make_icon.py)
tests/                     pytest suite
```

## Design decisions
- **Services separated from UI**: all logic is testable without a window.
- **Search with `LIKE`** (wildcards escaped) instead of FTS: instant for thousands of prompts and simpler to maintain.
- **Cards capped at 100** per view: CustomTkinter widgets are heavy, so use search for the rest.
- **Single-brace placeholders** `{NAME}` per spec; JSON like `{"a": 1}` is not mistaken for a variable.
