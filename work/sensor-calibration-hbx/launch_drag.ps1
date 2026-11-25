# Exploratory continuous footprint drag: widths 1..14 mm, 5 mm dwell positions.
Write-Host "=== Footprint drag: widths 1..14 mm, positions -20..+20 step 5 ===" -ForegroundColor Yellow
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_drag.py" `
  --port COM3
Write-Host "=== Drag capture ended ===" -ForegroundColor Green
