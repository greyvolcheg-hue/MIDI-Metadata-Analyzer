@echo off
echo Starting MIDI Metadata Analyzer...
echo.
npm start
echo.
echo.
if errorlevel 1 (
    echo ERROR: Failed to start the application!
    echo.
    echo Please check:
    echo - Node.js is installed
    echo - You ran "npm install" in this directory
    echo.
)
pause
