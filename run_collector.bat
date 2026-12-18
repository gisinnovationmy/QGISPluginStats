@echo off
cd /d "%~dp0"
python collector.py >> collector.log 2>&1
python countries.py >> collector.log 2>&1
