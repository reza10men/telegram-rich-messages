@echo off
chcp 65001 >nul
echo ==========================================================
echo   Telegram Skills Installer for Claude Code
echo   نصب خودکار اسکیل‌های تلگرام برای کلود کد
echo ==========================================================
echo.

set "CLAUDE_SKILLS=%USERPROFILE%\.claude\skills"
set "BOT_TARGET=%CLAUDE_SKILLS%\telegram-skills-bot"
set "SERVERLESS_TARGET=%CLAUDE_SKILLS%\telegram-serverless"
set "PROJECT_ROOT=%~dp0.."

echo [*] Installing telegram-skills-bot...
if not exist "%BOT_TARGET%" mkdir "%BOT_TARGET%"
xcopy /E /I /Y "%PROJECT_ROOT%\skills\telegram-skills-bot" "%BOT_TARGET%" >nul

echo [*] Installing telegram-serverless...
if not exist "%SERVERLESS_TARGET%" mkdir "%SERVERLESS_TARGET%"
xcopy /E /I /Y "%PROJECT_ROOT%\skills\telegram-serverless" "%SERVERLESS_TARGET%" >nul

echo [*] Running self-test validator...
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    python "%BOT_TARGET%\scripts\converter.py" "%BOT_TARGET%\scripts\templates\article_fa.md" >nul 2>&1
    if %ERRORLEVEL% EQU 0 echo [OK] Self-test passed successfully!
)

echo.
echo ==========================================================
echo   [SUCCESS] Skills installed successfully!
echo   🎉 اسکیل‌ها با موفقیت در کلود کد نصب شدند!
echo ==========================================================
echo.
echo اسکیل‌های آماده استفاده:
echo   /telegram-skills-bot  - طراحی و اعتبارسنجی پیام‌های غنی، جدول و دکمه‌ها
echo   /telegram-serverless     - میزبانی سرورلس، V8 هندلرها و دیتابیس تلگرام
echo ==========================================================
echo.
pause
