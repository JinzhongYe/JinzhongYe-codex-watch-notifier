@echo off
"D:\apple_watch\codex-watch-notifier\.venv\Scripts\python.exe" "D:\apple_watch\codex-watch-notifier\scripts\codex_complete.py" --env-file "D:\apple_watch\codex-watch-notifier\.env" --provider ntfy
exit /b %ERRORLEVEL%