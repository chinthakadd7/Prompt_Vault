@echo off
REM Builds dist\PromptVault.exe  (run from the project folder)
setlocal
if not exist .venv (
    py -3.11 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-dev.txt || goto :error
python tools\make_icon.py || goto :error
python -m pytest -q || goto :error

pyinstaller --noconfirm --clean --onefile --windowed ^
  --name PromptVault ^
  --icon assets\icons\promptvault.ico ^
  --add-data "database\schema.sql;database" ^
  --add-data "assets;assets" ^
  --collect-all customtkinter ^
  main.py || goto :error

echo.
echo Done: dist\PromptVault.exe
exit /b 0
:error
echo Build failed.
exit /b 1
