@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "frames_full" mkdir "frames_full"

title Lakhta Center 60s Showcase Render (AMD Radeon RX 6800 XT HIP GPU)
echo ============================================================
echo   Starting Lakhta Center 1440-Frame Showcase Render on RX 6800 XT
echo   Cycles HIP Hardware Acceleration (CPU rendering disabled)
echo   Output: E:\проекты с ИИ\lakhta_construction\frames_full\####
echo ============================================================

"E:\Program Files\Blender\blender.exe" -b "lakhta_center_construction.blend" -P "force_gpu.py" -o "//frames_full/####" -s 1 -e 1440 -a
if errorlevel 1 (
    echo [ERROR] Blender render failed!
    pause
    exit /b 1
)

echo ============================================================
echo   Encoding MP4 with ffmpeg (1920x1080 @ 24fps, CRF 16)...
echo ============================================================
ffmpeg -y -framerate 24 -i "frames_full\%%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 16 -preset medium "lakhta_center_showcase_full.mp4"
if errorlevel 1 (
    echo [ERROR] FFmpeg encoding failed!
    pause
    exit /b 1
)

echo ============================================================
echo   Render and MP4 encoding complete: lakhta_center_showcase_full.mp4
echo ============================================================
pause
