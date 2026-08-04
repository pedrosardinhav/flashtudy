@echo off
REM Builds the Python backend into a single executable using PyInstaller (Windows)
REM Requires: pip install pyinstaller

set DB_PATH=%~dp0..\data\flashstudy.db
set OUT_NAME=flashstudy_backend

python -m PyInstaller --onefile --add-data "%DB_PATH%;data" --name %OUT_NAME% backend\flask_app.py

if exist dist\%OUT_NAME%.exe (
  echo Copying dist\%OUT_NAME%.exe to backend\%OUT_NAME%.exe
  copy /Y dist\%OUT_NAME%.exe backend\%OUT_NAME%.exe
) else (
  echo Build failed: dist\%OUT_NAME%.exe not found
)

echo Done.
