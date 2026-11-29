@echo off
cd /d "C:\Users\blc\Desktop\VEXA-AI"
taskkill /F /IM VEXA.exe 2>nul
python -m PyInstaller --noconfirm --noconsole --onefile --name VEXA vexa_ai.py
copy /Y "dist\VEXA.exe" "C:\Users\blc\Desktop\VEXA\VEXA.exe"
start "" "C:\Users\blc\Desktop\VEXA\VEXA.exe"
