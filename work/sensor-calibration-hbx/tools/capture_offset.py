#!/usr/bin/env python3
"""Capture the course Exercise 02 Offset trials over USB serial.

The robot runs SurfaceSensors02. For each trial:
  1. place the robot on the reference surface;
  2. press Enter here to send 'W' (white) or 'G' (off-white);
  3. press the StampC3 button;
  4. the firmware records 50 fresh snapshots and prints 250 CSV rows.

Output is the six-column CSV expected by the course notebook
reflectance-exercise-02-baseline-offset.ipynb.
"""

import argparse
import sys
from pathlib import Path

import serial

HEADER = "test_name,trial_num,sample_num,sample_time,sensor_num,sensor_reading"


def read_until_done(ser, rows):
    while True:
        raw = ser.readline()
        if not raw:
            continue
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        if line.startswith("offsetTest_"):
            rows.append(line)
        elif line.startswith("# ARMED"):
            print(f"  {line}")
        elif line.startswith("# DONE"):
            print(f"  {line}")
            return True
        elif line.startswith("# TIMEOUT"):
            print(f"  {line}")
            return False
        elif line.startswith("# ERROR"):
            print(f"  {line}")
            return False
        elif line.startswith("test_name,"):
            continue
        # ignore other comments / warnings


def run_condition(ser, condition, trials, out_file):
    label = "white" if condition == "W" else "off-white"
    for index in range(1, trials + 1):
        input(f"\n[{label} {index}/{trials}] 放好车，按 Enter 发送 '{condition}' 准备采集...")
        ser.write(condition.encode("ascii"))
        ser.flush()
        # Give the firmware a moment to print ARMED.
        print("  等待 ARMED...")
        rows = []
        # Wait for ARMED, then prompt for the button.
        armed = False
        while not armed:
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if line.startswith("# ARMED"):
                print(f"  {line}")
                armed = True
            elif not line:
                continue
        # Do not block on input here: the firmware prints all 250 rows in one
        # burst after the 50-snapshot batch, so the script must read continuously.
        print("  现在按 StampC3 按钮开始采集；脚本正在读取...")
        ok = read_until_done(ser, rows)
        if rows:
            with out_file.open("a", encoding="utf-8", newline="") as handle:
                handle.write("\n".join(rows) + "\n")
            print(f"  写入 {len(rows)} 行 -> {out_file}")
        else:
            print("  没有收到数据行。")
        if not ok:
            print("  ⚠ 本次没有正常完成，建议标记为排除并重做。")


def main():
    parser = argparse.ArgumentParser(description="Capture Exercise 02 offset trials")
    parser.add_argument("--port", required=True, help="serial port, e.g. COM3")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "data" / "reflectance_exercise02.csv"),
    )
    parser.add_argument("--trials", type=int, default=3, help="number of white placements")
    parser.add_argument("--check", action="store_true", help="also capture one off-white placement")
    args = parser.parse_args()

    out_file = Path(args.out).expanduser()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    if out_file.exists():
        raise SystemExit(f"Refusing to overwrite {out_file}; move it or choose another --out")
    out_file.write_text(HEADER + "\n", encoding="utf-8")

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = 0.2
    ser.dtr = False
    ser.rts = False
    try:
        ser.open()
    except serial.SerialException as exc:
        raise SystemExit(
            f"打不开 {args.port}: {exc}\n先关掉 Arduino IDE 的串口监视器，确认端口。"
        )

    print(f"已连接 {args.port}；输出 {out_file}")
    print("白底参考：3 次独立摆放，每次 50 个快照。车必须静止，电机不转。")
    try:
        run_condition(ser, "W", args.trials, out_file)
        if args.check:
            run_condition(ser, "G", 1, out_file)
    except KeyboardInterrupt:
        print("\n已退出。")
    finally:
        ser.close()
    print(f"\n完成：{out_file}")


if __name__ == "__main__":
    main()
