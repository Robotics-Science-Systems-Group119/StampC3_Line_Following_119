# Exercise 07 footprint: selected DN4 (index 3), widths 14/8/4 mm, repeat 8 mm.
Write-Host "=== Exercise 07 Footprint: DN4 (index 3), widths 14/8/4, repeat 8 ===" -ForegroundColor Yellow
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_footprint.py" `
  --port COM3 --sensor 3 --widths 14,8,4 `
  --position-max 20 --position-step 2 --direction increasing `
  --repeat-width 8
Write-Host "=== Footprint 采集结束 ===" -ForegroundColor Green
