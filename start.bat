@echo off
cd /d "%~dp0"
where npm >nul 2>nul || (echo Please install Node.js LTS from https://nodejs.org first, then run this again. & pause & exit /b 1)
if not exist node_modules\electron call npm install || (pause & exit /b 1)
call npm start
if errorlevel 1 pause
