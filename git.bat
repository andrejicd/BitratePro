@echo off
title BitratePro - GitHub Push & Release
echo ===================================================
echo        BitratePro GitHub Automation
echo ===================================================
echo.

echo [1/5] Pokretanje build_ipk.py...
python build_ipk.py
if %ERRORLEVEL% neq 0 (
    echo GRESKA: Neuspesno kreiranje IPK paketa!
    pause
    exit /b %ERRORLEVEL%
)
echo.

for /f "delims=" %%i in ('python -c "import re; print(re.search(r'__version__\s*=\s*\"([^\"]+)\"', open('src/bitratepro/__init__.py', encoding='utf-8').read()).group(1))"') do set APP_VERSION=%%i
echo Detektovana verzija: %APP_VERSION%
echo.

echo [2/5] Unesite poruku za commit:
set /p commit_msg="Poruka: "
if "%commit_msg%"=="" set commit_msg=Update BitratePro v%APP_VERSION%
echo.

echo [3/5] Dodavanje fajlova i commit...
git add .
git commit -m "%commit_msg%"
echo.

echo [4/5] Slanje na GitHub (main)...
git push -u origin main
if %ERRORLEVEL% neq 0 (
    echo GRESKA: Neuspesan push na GitHub!
    echo Proverite da li je repo kreiran na: https://github.com/andrejicd/BitratePro
    pause
    exit /b %ERRORLEVEL%
)
echo.

echo [5/5] Da li zelite da objavite Release tag v%APP_VERSION%? (y/n)
set /p make_release="Izbor: "
if /i "%make_release%"=="y" (
    git tag -d v%APP_VERSION% >nul 2>&1
    git push origin :refs/tags/v%APP_VERSION% >nul 2>&1
    git tag v%APP_VERSION%
    git push origin v%APP_VERSION%
    echo USPESNO! GitHub Actions ce kreirati Release sa .ipk paketom.
) else (
    echo USPESNO! Kod je poslat na GitHub.
)
pause
