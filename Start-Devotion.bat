@echo off
setlocal
cd /d "%~dp0"
title Project Devotion 3.0
echo Project Devotion - keep this window open while using the estate.
py -3 -c "import sys,sqlite3;sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if not errorlevel 1 (
    py -3 app.py --open
    goto done
)
python -c "import sys,sqlite3;sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if not errorlevel 1 (
    python app.py --open
    goto done
)
echo Please install Python 3.11 or newer with SQLite from python.org and try again.
:done
pause
