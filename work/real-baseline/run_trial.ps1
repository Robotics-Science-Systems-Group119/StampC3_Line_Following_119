param(
    [string]$Trial = "02"
)
# Real line-following baseline, one trial per file.
# Usage: .\run_trial.ps1 -Trial 02
$out = "D:\work space\robotics\StampC3projects\work\real-baseline\real-trial$Trial.csv"
if (Test-Path $out) {
    throw "Refusing to overwrite: $out"
}
Write-Host "=== 抓取窗口已启动；看到数据后按小车按钮开始 trial $Trial ===" -ForegroundColor Yellow
& "D:\work space\robotics\StampC3projects\ass1-motors-hbx\capture-wifi.ps1" `
  -Seconds 40 `
  -OutFile $out `
  -ExpectedHeader "timestamp_ms,pose_x,pose_y,pose_theta,left_pwm,right_pwm,left_encoder_count,right_encoder_count,surface_0,surface_1,surface_2,surface_3,surface_4,signal"
Write-Host "=== trial $Trial 抓取结束；检查 CSV 后断电、放回 START ===" -ForegroundColor Green
