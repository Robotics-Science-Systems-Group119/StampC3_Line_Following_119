#!/usr/bin/env python3
"""Capture the course Exercise 03 Saturation trials over USB serial.

The robot runs SurfaceSaturation. For each printed tone:
  1. place the robot on the tone so all five sensors see the same patch;
  2. press Enter here to send S<surface_value>;
  3. press the StampC3 button;
  4. the firmware records 50 fresh snapshots and prints 350 CSV rows.

Output is the seven-column CSV expected by
reflectance-exercise-03-saturation.ipynb.
"""

import argparse
import time
from pathlib import Path

import serial

HEADER = "test_name,surface_value,trial_num,sample_num,sample_time,sensor_num,sensor_reading"


def read_until_done(ser, rows):
    deadline = time.time() + 10.0
    while time.time() < deadline:
        raw = ser.readline()
        if not raw:
            continue
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        if line.startswith("saturationTest,"):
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
    print("  ⚠ 10 s 内没有收到 # DONE；检查固件/串口。")
    return False


def send_command(ser, command, wait_armed=False):
    ser.write((command + "\n").encode("ascii"))
    ser.flush()
    if wait_armed:
        deadline = time.time() + 3.0
        while time.time() < deadline:
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if line.startswith("# ARMED"):
                print(f"  {line}")
                return True
            if line.startswith("# ERROR"):
                print(f"  {line}")
                return False
        print("  ⚠ 3 s 内没有收到 # ARMED；检查固件是否运行、CDC On Boot 是否为 Disabled。")
        return False


def main():
    parser = argparse.ArgumentParser(description="Capture Exercise 03 saturation trials")
    parser.add_argument("--port", required=True, help="serial port, e.g. COM3")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument(
        "--values",
        default="255,204,153,102,51,0",
        help="comma-separated 8-bit surface values, light to dark; default 255,204,153,102,51,0",
    )
    parser.add_argument("--trials", type=int, default=1, help="forward passes; even passes reverse the order")
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "data" / "reflectance_exercise03.csv"),
    )
    args = parser.parse_args()

    values = [int(v.strip()) for v in args.values.split(",") if v.strip() != ""]
    for value in values:
        if not 0 <= value <= 255:
            raise SystemExit(f"surface value out of range: {value}")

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
    print("把车放在灰度块上，五路尽量都覆盖同一种色调；电机不转，采集时不要碰车。")
    try:
        for trial in range(1, args.trials + 1):
            order = values if trial % 2 == 1 else list(reversed(values))
            send_command(ser, f"T{trial}")
            time.sleep(0.2)
            for value in order:
                input(
                    f"\n[trial {trial}, surface_value={value}] 放好车，按 Enter 发送 S{value}..."
                )
                if not send_command(ser, f"S{value}", wait_armed=True):
                    print("  未成功 arm，跳过这一档。")
                    continue
                print("  现在按 StampC3 按钮开始采集；脚本正在读取...")
                rows = []
                ok = read_until_done(ser, rows)
                if rows:
                    with out_file.open("a", encoding="utf-8", newline="") as handle:
                        handle.write("\n".join(rows) + "\n")
                    print(f"  写入 {len(rows)} 行 -> {out_file}")
                else:
                    print("  没有收到数据行。")
                if not ok:
                    print("  ⚠ 本次没有正常完成，建议标记为排除并重做。")
    except KeyboardInterrupt:
        print("\n已退出。")
    finally:
        ser.close()
    print(f"\n完成：{out_file}")


if __name__ == "__main__":
    main()
