# Exercise 03 Saturation: 255,204,153,102,51,0 (100..0 percent).
Write-Host "=== Exercise 03 Saturation: 6 个灰度档 ===" -ForegroundColor Yellow
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_saturation.py" `
  --port COM3 --values 255,204,153,102,51,0 --trials 1
Write-Host "=== Saturation 采集结束；检查 data\reflectance_exercise03.csv ===" -ForegroundColor Green
