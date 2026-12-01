@echo off
cd /d "%~dp0"
set "PATH=C:\Program Files\nodejs;%APPDATA%\npm;%PATH%"
echo Se abrira el navegador. Entra a Cloudflare y pulsa Allow.
call "C:\Program Files\nodejs\npx.cmd" wrangler login
echo.
call "C:\Program Files\nodejs\npx.cmd" wrangler whoami
echo.
echo Si arriba sale tu correo, ya quedo. Cierra esta ventana y avisame.
pause
