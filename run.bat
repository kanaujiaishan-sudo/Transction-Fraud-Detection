@echo off
cd /d "%~dp0"
echo ===============================================================
echo  Real-Time Financial Fraud Detection and Monitoring System
echo ===============================================================
echo Starting server on http://localhost:8000 ...
start http://localhost:8000
python server.py --data PS_20174392719_1491204439457_log.csv --limit 10000 --rate 25 --port 8000
pause
