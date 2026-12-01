@echo off
cd /d "%~dp0"
echo Abriendo Sombra del Bosque en http://localhost:8000
echo Deja esta ventana abierta mientras juegas. Ciérrala para apagar el servidor.
start "" http://localhost:8000
node tools\serve.mjs
pause
