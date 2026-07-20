@echo off
chcp 65001 >nul
echo 正在启动供应链管理系统...
call venv\Scripts\activate
streamlit run app.py
pause