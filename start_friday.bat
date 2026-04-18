@echo off
color 0B
echo ==============================================
echo       FRIDAY OS Initialization Sequence
echo ==============================================
echo.
echo [1] Ensuring native Python dependencies are met...
python -m pip install -r requirements.txt

echo.
echo [2] Bringing Local Llama 3.1 Neural Net online...
start cmd /k "ollama run llama3.1"

echo.
echo [3] Wait 5 seconds for Ollama API to handshake...
timeout /t 5 >nul

echo.
echo [4] Booting FRIDAY APEX CORE...
python friday.py
pause
