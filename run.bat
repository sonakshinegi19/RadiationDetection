@echo off
echo Installing dependencies...
pip install numpy matplotlib pillow requests
echo.
echo Starting Radiation Monitor...
python radiation_monitor.py
pause