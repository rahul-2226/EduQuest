@echo off
echo Installing dependencies if missing...
pip install -r requirements.txt
echo Checking for data migration...
python migrate.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Database migration failed. 
    echo Please make sure MySQL is running and you have created the 'eduquest' database.
    echo Check the error message above for details.
    pause
    exit /b
)
echo Starting EduQuest Backend...
python app.py
pause
