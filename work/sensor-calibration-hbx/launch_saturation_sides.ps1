# Exercise 03 Saturation: two shifted passes for the outer channels.
# Pass 1 = shift left (s0/DN1); pass 2 = shift right (s4/DN5).
Write-Host "=== Saturation sides: trial 1 = LEFT (s0), trial 2 = RIGHT (s4) ===" -ForegroundColor Yellow
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_saturation.py" `
  --port COM3 --values 255,204,153,102,51,0 --trials 2 `
  --out "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\data\reflectance_exercise03_sides.csv"
Write-Host "=== Sides 采集结束；trial 1 用 s0，trial 2 用 s4 ===" -ForegroundColor Green
