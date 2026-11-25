#!/usr/bin/env python3
"""Continuous 5 mm-dwell drag across the black strips (exploratory).

The robot runs SurfaceFootprint with the C continuous mode. The user follows a
fixed sequence of strip widths and positions; the script logs the 10 ms stream
(timestamp_us, s0..s4). The analysis later segments the dwell plateaus and
assigns the known width/position labels in order.

This is an exploratory traverse. The course's controlled Exercise 07 uses
stationary batches; this run must be reported as exploratory, not as the
controlled strip scan.
"""

import argparse
import sys
import threading
import time
from pathlib import Path

import serial

HEADER = "sample_time,sensor_0,sensor_1,sensor_2,sensor_3,sensor_4"


def reader(ser, handle):
    while True:
        try:
            raw = ser.readline()
        except (serial.SerialException, OSError):
            return
        if not raw:
            continue
        line = raw.decode("utf-8", errors="replace").strip()
        if not line or line.startswith("#") or line.startswith("timestamp"):
            continue
        fields = line.split(",")
        if len(fields) == 6:
            handle.write(line + "\n")
            handle.flush()


def main():
    parser = argparse.ArgumentParser(description="Continuous drag capture")
    parser.add_argument("--port", required=True)
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "data" / "reflectance_exercise07_drag.csv"),
    )
    parser.add_argument(
        "--widths",
        default="1,2,3,4,5,6,8,9,10,11,12,14",
        help="strip widths in the order you will visit them (default 1..14 available widths)",
    )
    parser.add_argument(
        "--positions",
        default="-20,-15,-10,-5,0,5,10,15,20",
        help="positions in mm, in the order you will dwell",
    )
    args = parser.parse_args()

    widths = [int(v.strip()) for v in args.widths.split(",") if v.strip()]
    positions = [float(v.strip()) for v in args.positions.split(",") if v.strip()]

    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise SystemExit(f"Refusing to overwrite {out}")

    ser = serial.Serial()
    ser.port = args.port
    ser.baudrate = args.baud
    ser.timeout = 0.2
    ser.dtr = False
    ser.rts = False
    try:
        ser.open()
    except serial.SerialException as exc:
        raise SystemExit(f"打不开 {args.port}: {exc}\n先关掉 Arduino IDE 串口监视器。")

    print(f"已连接 {args.port}; 输出 {out}")
    print("\n顺序（宽度从 1 到 14 mm，每个宽度按位置从 -20 到 +20 mm，5 mm 步长）：")
    for width in widths:
        pos_text = " ".join(f"{p:+.0f}" for p in positions)
        print(f"  {width:>2} mm: {pos_text}")
    print("\n每个位置停 2–3 s；不要漏点/加点。黑白参考沿用已有文件，不再采。")
    print("准备好后按 Enter 开始；整个序列做完后再按 Enter 结束。")

    input("\n按 Enter 开始连续记录...")
    out.write_text(HEADER + "\n", encoding="utf-8")
    handle = out.open("a", encoding="utf-8", newline="")
    thread = threading.Thread(target=reader, args=(ser, handle), daemon=True)
    thread.start()

    ser.write(b"C\n")
    ser.flush()
    print("已发送 C；开始拖动。完成后回到这里按 Enter 停止。")

    try:
        input()
    except KeyboardInterrupt:
        print("\n中断。")
    finally:
        ser.write(b"C\n")
        ser.flush()
        time.sleep(0.2)
        handle.close()
        ser.close()
    print(f"完成：{out}")


if __name__ == "__main__":
    main()
