@echo off
setlocal

set FAMILY=SourceArabicSans
set UPRIGHT_WEIGHTS=Black Bold ExtraLight Light Medium Regular Semibold

:: find makeotf
for /f %%a in ('where makeotf') do set MAKEOTF_PATH=%%a
if "%MAKEOTF_PATH%" == "" goto error_makeotf_not_found

set TARGET_PATH=%~dp0\target\
set TARGET_OTF_PATH=%TARGET_PATH%OTF\
set TARGET_TTF_PATH=%TARGET_PATH%TTF\

if exist "%TARGET_PATH%" rmdir /s /q "%TARGET_PATH%"
mkdir "%TARGET_OTF_PATH%"
mkdir "%TARGET_TTF_PATH%"

set x=%UPRIGHT_WEIGHTS%
:loop_upright
for /f "tokens=1*" %%a in ("%x%") do (
    call :build_font Upright %%a
    set x=%%b
)
if defined x goto loop_upright

endlocal
goto :eof

:: Build Font
:: %1 - Upright/Italic
:: %2 - Weight
:build_font
set FONT_DIR=%~dp0%1\Instances\%2
echo include (../../../../features.fea);> "%FONT_DIR%\font.ufo\features.fea"
call makeotf -f "%FONT_DIR%\font.ufo" -r -gs -omitMacNames
call otf2ttf "%FONT_DIR%\%FAMILY%-%2.otf"
call ttfcomponentizer "%FONT_DIR%\%FAMILY%-%2.ttf"
move /y "%FONT_DIR%\%FAMILY%-%2.otf" "%TARGET_OTF_PATH%"
move /y "%FONT_DIR%\%FAMILY%-%2.ttf" "%TARGET_TTF_PATH%"
goto :eof

:error_makeotf_not_found
echo makeotf command not found. Install Adobe Font Development Kit for OpenType (https://github.com/adobe-type-tools/afdko/).
endlocal
exit /b 1
