@echo off
chcp 65001 >nul
echo ==========================================================
echo   Telegram Skills Installer for Claude Code
echo   نصب خودکار اسکیل‌های تلگرام برای کلود کد
echo ==========================================================
echo.

set "CLAUDE_SKILLS=%USERPROFILE%\.claude\skills"
set "RICH_TARGET=%CLAUDE_SKILLS%\telegram-rich-messages"
set "SERVERLESS_TARGET=%CLAUDE_SKILLS%\telegram-serverless"
set "PROJECT_ROOT=%~dp0.."

echo [*] Installing telegram-rich-messages...
if not exist "%RICH_TARGET%" mkdir "%RICH_TARGET%"
xcopy /E /I /Y "%PROJECT_ROOT%\skills\telegram-rich-messages" "%RICH_TARGET%" >nul

echo [*] Installing telegram-serverless...
if not exist "%SERVERLESS_TARGET%" mkdir "%SERVERLESS_TARGET%"
xcopy /E /I /Y "%PROJECT_ROOT%\skills\telegram-serverless" "%SERVERLESS_TARGET%" >nul

echo.
echo ==========================================================
echo   [SUCCESS] Skills installed successfully!
echo   🎉 اسکیل‌ها با موفقیت در کلود کد نصب شدند!
echo ==========================================================
echo.
echo اسکیل‌های آماده استفاده:
echo   /telegram-rich-messages  - طراحی و اعتبارسنجی پیام‌های غنی، جدول و دکمه‌ها
echo   /telegram-serverless     - میزبانی سرورلس، V8 هندلرها و دیتابیس تلگرام
echo ==========================================================
echo.
pause
