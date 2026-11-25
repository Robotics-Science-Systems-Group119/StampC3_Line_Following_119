# Retest one point: surface_value=0 with the robot shifted RIGHT so s4/DN5 sees black.
Write-Host "=== s4 zero retest: 车向右移，让 s4/DN5 压到 0% 黑块上 ===" -ForegroundColor Yellow
& "D:\Anaconda3\envs\dailyworks\python.exe" `
  "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\tools\capture_saturation.py" `
  --port COM3 --values 0 --trials 1 `
  --out "D:\work space\robotics\StampC3projects\work\sensor-calibration-hbx\data\reflectance_exercise03_s4_zero.csv"
Write-Host "=== s4 zero 采集结束 ===" -ForegroundColor Green
