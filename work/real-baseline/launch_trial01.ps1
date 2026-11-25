# Real line-following baseline, trial 01.
# The robot must be on the A3 START, powered, and connected to StampC3-hbx.
Write-Host "=== 抓取窗口已启动；看到数据后按小车按钮开始 trial 01 ===" -ForegroundColor Yellow
& "D:\work space\robotics\StampC3projects\ass1-motors-hbx\capture-wifi.ps1" `
  -Seconds 40 `
  -OutFile "D:\work space\robotics\StampC3projects\work\real-baseline\real-trial01.csv" `
  -ExpectedHeader "timestamp_ms,pose_x,pose_y,pose_theta,left_pwm,right_pwm,left_encoder_count,right_encoder_count,surface_0,surface_1,surface_2,surface_3,surface_4,signal"
Write-Host "=== trial 01 抓取结束；检查 CSV 后断电、放回 START，再跑 trial 02 ===" -ForegroundColor Green
