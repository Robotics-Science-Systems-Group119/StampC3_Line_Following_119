#Requires -Version 7
<#
.SYNOPSIS
    探测 StampC3 是否在线（走它自己的 WiFi 热点），或抓它发出的 CSV。

.DESCRIPTION
    机器人是热点、电脑是客户端——和串口那边正好相反：
      · 固件 RobotWifiAP_c::begin() 起一个 softAP（SSID/密码见 .ino 顶部）
      · 同一个类在 80 端口起 TCP 服务器，同时只接受 1 个客户端
      · IP 固定 192.168.4.1 —— ESP32 softAP 的默认值，代码里没改过

    所以用法是：先把电脑手动连到那个热点，再跑本脚本。

    ⚠️ 一个网卡只能连一个 WiFi。连上机器人热点就会掉 eduroam（断网），
    抓完记得切回来。要同时上网得走有线或者用手机当接收端。

    ⚠️ 上传固件仍然必须插 USB 线。WiFi 只省掉「跑数据时」那根线。

    ⚠️ 目前固件把 publishTelemetry 注释掉了（Controller.cpp:262），
    所以就算连上也收不到任何数据。但 -Probe 模式不依赖它：
    只要 listen socket 建起来了，TCP 握手就能完成——连得上就说明固件在跑。
    这正是「拔掉 USB 后小车还活着吗」需要的判据。

.PARAMETER Target
    机器人 IP。默认 192.168.4.1。

.PARAMETER Port
    TCP 端口。默认 80，对应 .ino 里 RobotWifiAP_c 构造函数的第三个参数。

.PARAMETER ConnectTimeoutMs
    连接超时。默认 3000 ms。热点在但不在同一个网络时也会走到这个超时。

.PARAMETER Seconds
    连上后监听多少秒。0（默认）= 只探测连通性，立刻退出。
    不给 -Seconds 就等同于 -Probe。

.PARAMETER Probe
    显式要求只探测连通性，不监听。与省略 -Seconds 等价。

.PARAMETER OutFile
    把收到的 CSV 行写到这里。相对路径按脚本所在目录（= 项目根）解析。
    不给就只打印到屏幕。

.PARAMETER Force
    允许覆盖已存在的 -OutFile。默认**拒绝覆盖**并报错退出。
    测量数据是一次性的，抓废了没法重来，所以这里宁可报错，也不要静默覆盖。

.PARAMETER ExpectedHeader
    与 capture-serial.ps1 同义：只用于判断表头抓全没有、以及在半路接上时事后补写。
    换练习必须改，列名各不相同（见交接文档那条硬规则）。

.EXAMPLE
    # 只探测：连得上就是活的。用来验证拔掉 USB 后小车还在不在
    .\capture-wifi.ps1 -Probe

.EXAMPLE
    # 连着看 30 秒有什么数据过来
    .\capture-wifi.ps1 -Seconds 30

.EXAMPLE
    cd "D:\work space\robotics\StampC3projects"
    .\capture-wifi.ps1 -Seconds 210 -OutFile 数据\motor_exercise04_saturation.csv `
      -ExpectedHeader "wheel,direction,PWM,trial_num,sample_num,settled_speed_cps,speed_mm_s,dt_ms,time_ms,encoder_count,other_encoder_count"
#>
[CmdletBinding()]
param(
    [string]$Target = "192.168.4.1",
    [int]$Port = 80,
    [int]$ConnectTimeoutMs = 3000,
    [int]$Seconds = 0,
    [switch]$Probe,
    [string]$OutFile,
    [switch]$Force,
    [string]$ExpectedHeader = "trial_num,sample_num,timestamp_ms,requested_left_pwm,requested_right_pwm,left_encoder_count,right_encoder_count,left_speed_mm_s,right_speed_mm_s"
)

$ErrorActionPreference = "Stop"

$ProbeOnly = $Probe -or ($Seconds -le 0)

# --- 什么算一行 CSV ---
# 判据是「行型」不是列名：第一个字段是裸标识符或数字，且紧跟一个逗号。
# 理由和 capture-serial.ps1 里一样——表头第一列的名字在数据行里根本不出现
# （表头是 wheel,...，数据行是 left,...），拿列名匹配会把整份数据丢掉。
# 走 TCP 不会有 ESP-ROM 启动横幅，但固件若往 server 打调试行仍会被挡在这里。
$CsvLinePattern = '^(?:[A-Za-z_][A-Za-z0-9_.\-]*|-?\d+),'

$FirstColumn = ($ExpectedHeader -split ',')[0].Trim()
if (-not $FirstColumn) {
    throw "-ExpectedHeader 至少要有一列，例如 ""wheel,direction,..."""
}
$HeaderPattern = '^' + [regex]::Escape($FirstColumn) + ','

# ---------- 连接 ----------
# 先说清楚前置条件再动手：连不上最常见的原因是电脑根本没连到那个热点，
# 而不是固件有问题。把两种情况在输出里分开，省得对着超时瞎猜。
Write-Host ""
Write-Host "目标    : $Target`:$Port" -ForegroundColor Cyan
Write-Host "模式    : $(if ($ProbeOnly) { '探测连通性' } else { "监听 $Seconds 秒" })"
Write-Host ""

$client = [System.Net.Sockets.TcpClient]::new()
try {
    $connected = $client.ConnectAsync($Target, $Port).Wait($ConnectTimeoutMs)
    if (-not $connected) {
        throw "连接超时（$ConnectTimeoutMs ms）"
    }
}
catch {
    # ConnectAsync 的异常包在 AggregateException 里，内层的消息才有用
    $reason = if ($_.Exception.InnerException) {
        $_.Exception.InnerException.Message
    } else {
        $_.Exception.Message
    }

    Write-Host "✗ 连不上 $Target`:$Port —— $reason" -ForegroundColor Red
    Write-Host ""
    Write-Host "按这个顺序查：" -ForegroundColor Yellow
    Write-Host "  1. 电脑连到机器人的热点了吗？（看 WiFi 列表里有没有 .ino 顶部那个 SSID）"
    Write-Host "  2. 小车开机了吗？扩展板上的 ON/OFF 按过了吗？"
    Write-Host "  3. 离得太远？这是 2.4G 热点，隔一堵墙就可能掉。"
    Write-Host ""
    $client.Dispose()
    exit 1
}

Write-Host "✓ 已连上 $Target`:$Port —— 固件正在运行，TCP 服务器在线。" -ForegroundColor Green
Write-Host ""

if ($ProbeOnly) {
    $client.Dispose()
    exit 0
}

# ---------- 监听 ----------
# 相对路径按「脚本所在目录」解析，而不是当前目录。
# 脚本放在项目根目录，所以 -OutFile 数据\xxx.csv 会落在预期位置。
$writer = $null
if ($OutFile) {
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $full = if ([System.IO.Path]::IsPathRooted($OutFile)) {
        $OutFile
    } else {
        Join-Path $scriptDir $OutFile
    }
    # 默认不覆盖：StreamWriter 的第二个参数是 append=false，撞名即清空。
    # 数据文件是一次性的，所以先拦一道，要覆盖得显式说 -Force。
    if ((Test-Path $full) -and -not $Force) {
        Write-Host "✗ 文件已存在，拒绝覆盖：$full" -ForegroundColor Red
        Write-Host "  换个文件名，或确实要覆盖就加 -Force。" -ForegroundColor Yellow
        Write-Host "  （旧数据抓废了没法重来，所以默认拦下来。）" -ForegroundColor DarkGray
        $client.Dispose()
        exit 1
    }

    $writer = [System.IO.StreamWriter]::new($full, $false, [System.Text.UTF8Encoding]::new($false))
    $writer.AutoFlush = $true
    Write-Host "输出到  : $full" -ForegroundColor Cyan
    Write-Host ""
}

$deadline = (Get-Date).AddSeconds($Seconds)
$count = 0
$dropped = 0

try {
    $stream = $client.GetStream()
    # 用 500ms 读超时做「没有新行」的信号，和串口那边的做法一致。
    $stream.ReadTimeout = 500
    $reader = [System.IO.StreamReader]::new($stream, [System.Text.Encoding]::UTF8)

    while ((Get-Date) -lt $deadline) {
        try {
            $line = $reader.ReadLine()
        }
        catch [System.IO.IOException] {
            # 读超时不是错误，只是这段时间没数据，继续等
            continue
        }

        if ($null -eq $line) {
            Write-Host "对端关闭了连接。" -ForegroundColor Yellow
            break
        }

        $line = $line.TrimEnd("`r")
        if ($line -eq "") { continue }

        if ($line -notmatch $CsvLinePattern) {
            Write-Host "  [丢弃] $line" -ForegroundColor DarkGray
            $dropped++
            continue
        }

        Write-Host $line
        if ($writer) { $writer.WriteLine($line) }
        $count++
    }
}
finally {
    $client.Dispose()
    if ($writer) {
        $writer.Dispose()

        # 从半路接上时文件里没有表头，pandas 会把第一行数据当列名。补一行。
        $lines = Get-Content $full -ErrorAction SilentlyContinue
        $hasHeader = $lines | Where-Object { $_ -match $HeaderPattern } | Select-Object -First 1
        if ($count -gt 0 -and $lines -and -not $hasHeader) {
            Write-Host ""
            Write-Host "文件里没有表头（从半路接上的），已按 -ExpectedHeader 补上：" -ForegroundColor Yellow
            Write-Host "  $ExpectedHeader" -ForegroundColor Yellow
            Write-Host "  如果这串不是这一轮固件真正打印的表头，补进去的列名就是错的——" -ForegroundColor Yellow
            Write-Host "  保险做法：先复位板子，再起抓取，最后按按钮。" -ForegroundColor Yellow
            @($ExpectedHeader) + $lines | Set-Content -Path $full -Encoding utf8
        }
    }

    Write-Host ""
    if ($dropped -gt 0) {
        Write-Host "已丢弃 $dropped 行非 CSV 输出。" -ForegroundColor DarkGray
    }

    if ($count -eq 0) {
        Write-Host "连上了，但一秒内什么都没收到。" -ForegroundColor Yellow
        Write-Host "这是预期的——publishTelemetry 在 Controller.cpp:262 被注释掉了。" -ForegroundColor Yellow
    } else {
        Write-Host "共 $count 行" -ForegroundColor Green
        if ($writer) { Write-Host "已保存到：$full" -ForegroundColor Green }
    }
}
