# Exercise 02 Offset capture: 3 independent white placements.
Write-Host "=== Exercise 02 Offset: 3 次独立白底摆放 ===" -ForegroundColor Yellow
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_offset.py" `
  --port COM3 --trials 3
Write-Host "=== Offset 采集结束；检查 data\reflectance_exercise02.csv ===" -ForegroundColor Green
