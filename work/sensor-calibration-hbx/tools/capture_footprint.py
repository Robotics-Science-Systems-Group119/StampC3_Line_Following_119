#!/usr/bin/env python3
"""Capture the course Exercise 07 spatial-footprint trials over USB serial.

The robot runs SurfaceFootprint. The selected sensor is aligned by hand with a
black strip; the script records 50 stationary snapshots at each position.
References are captured separately as footprintWhiteReference and
footprintBlackReference.

Outputs:
  reflectance_exercise07.csv             10-column strip scans
  reflectance_exercise07_references.csv 7-column white/black references
"""

import argparse
import time
from pathlib import Path

import serial

FOOTPRINT_HEADER = (
    "test_name,surface_value,trial_num,sample_num,sample_time,sensor_num,"
    "sensor_reading,rectangle_width_mm,direction,position_mm"
)
REFERENCE_HEADER = (
    "test_name,surface_value,trial_num,sample_num,sample_time,sensor_num,sensor_reading"
)


def read_until_done(ser, prefix, rows):
    deadline = time.time() + 10.0
    while time.time() < deadline:
        raw = ser.readline()
        if not raw:
            continue
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        if line.startswith(prefix):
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
        print("  ⚠ 3 s 内没有收到 # ARMED；检查固件/串口。")
        return False


def append_rows(path, rows):
    if not rows:
        return
    with path.open("a", encoding="utf-8", newline="") as handle:
        handle.write("\n".join(rows) + "\n")


def capture_reference(ser, refs_file, trial, kind):
    label = "WHITE" if kind == "W" else "BLACK"
    input(
        f"\n[{label} reference, trial {trial}] 把选定的传感器放到大面积{'白' if kind == 'W' else '黑'}色上，按 Enter 发送 {kind}..."
    )
    send_command(ser, f"T{trial}")
    time.sleep(0.2)
    if not send_command(ser, kind, wait_armed=True):
        print("  未成功 arm，跳过这组参考。")
        return
    print("  现在按 StampC3 按钮；脚本正在读取...")
    rows = []
    ok = read_until_done(ser, "footprintWhiteReference," if kind == "W" else "footprintBlackReference,", rows)
    append_rows(refs_file, rows)
    print(f"  写入 {len(rows)} 行参考 -> {refs_file}" + ("" if ok else "（未正常完成）"))


def main():
    parser = argparse.ArgumentParser(description="Capture Exercise 07 footprint trials")
    parser.add_argument("--port", required=True, help="serial port, e.g. COM3")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data" / "reflectance_exercise07.csv"))
    parser.add_argument("--refs", default=str(Path(__file__).resolve().parent.parent / "data" / "reflectance_exercise07_references.csv"))
    parser.add_argument("--sensor", type=int, default=3, help="selected sensor index 0..4 (default DN4=3)")
    parser.add_argument("--widths", default="14,8,4", help="strip widths mm, broad to narrow")
    parser.add_argument("--position-max", type=float, default=20.0)
    parser.add_argument("--position-step", type=float, default=2.0)
    parser.add_argument("--direction", default="increasing", choices=["increasing", "decreasing"])
    parser.add_argument("--ref-trials", type=int, default=1)
    parser.add_argument("--repeat-width", type=float, help="optional width to repeat in the opposite direction")
    args = parser.parse_args()

    widths = [int(v.strip()) for v in args.widths.split(",") if v.strip()]
    positions = []
    value = -args.position_max
    while value <= args.position_max + 1e-9:
        positions.append(round(value, 3))
        value += args.position_step

    out_file = Path(args.out).expanduser()
    refs_file = Path(args.refs).expanduser()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    refs_file.parent.mkdir(parents=True, exist_ok=True)
    for path in (out_file, refs_file):
        if path.exists():
            raise SystemExit(f"Refusing to overwrite {path}; move it or choose another path")
    out_file.write_text(FOOTPRINT_HEADER + "\n", encoding="utf-8")
    refs_file.write_text(REFERENCE_HEADER + "\n", encoding="utf-8")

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

    sensor_name = f"DN{args.sensor + 1} (index {args.sensor})"
    print(f"已连接 {args.port}")
    print(f"输出：{out_file}")
    print(f"参考：{refs_file}")
    print(f"选定传感器：{sensor_name}；扫描位置 {positions[0]:+.0f}..{positions[-1]:+.0f} mm，步长 {args.position_step} mm")
    print("电机不转；每次移动后停手，等读数稳定再按按钮。")
    try:
        for trial in range(1, args.ref_trials + 1):
            capture_reference(ser, refs_file, trial, "W")
            capture_reference(ser, refs_file, trial, "B")

        trial = 1
        for width in widths:
            send_command(ser, f"T{trial}")
            time.sleep(0.2)
            print(
                f"\n=== 宽度 {width} mm，trial {trial}，{args.direction} ==="
            )
            print(
                f"把 {sensor_name} 对准黑条中心；从白区开始，按位置逐点移动。"
            )
            for position in positions:
                input(
                    f"  [{width} mm, {position:+.0f} mm] 移到该位置并停手，按 Enter 发送 F..."
                )
                command = f"F,{width},{args.direction},{position:g}"
                if not send_command(ser, command, wait_armed=True):
                    print("    未成功 arm，跳过这个位置。")
                    continue
                print("    按 StampC3 按钮；脚本正在读取...")
                rows = []
                ok = read_until_done(ser, "footprintTest,", rows)
                append_rows(out_file, rows)
                print(f"    写入 {len(rows)} 行" + ("" if ok else "（未正常完成）"))
            trial += 1

        if args.repeat_width is not None:
            repeat_direction = "decreasing" if args.direction == "increasing" else "increasing"
            send_command(ser, f"T{trial}")
            time.sleep(0.2)
            print(
                f"\n=== 重复宽度 {args.repeat_width:g} mm，trial {trial}，{repeat_direction} ==="
            )
            print(f"重新对准 {sensor_name}，再走一遍同一宽度。")
            for position in positions:
                input(
                    f"  [{args.repeat_width:g} mm, {position:+.0f} mm] 移到该位置并停手，按 Enter 发送 F..."
                )
                command = f"F,{args.repeat_width:g},{repeat_direction},{position:g}"
                if not send_command(ser, command, wait_armed=True):
                    print("    未成功 arm，跳过这个位置。")
                    continue
                print("    按 StampC3 按钮；脚本正在读取...")
                rows = []
                ok = read_until_done(ser, "footprintTest,", rows)
                append_rows(out_file, rows)
                print(f"    写入 {len(rows)} 行" + ("" if ok else "（未正常完成）"))
    except KeyboardInterrupt:
        print("\n已退出。")
    finally:
        ser.close()
    print(f"\n完成：{out_file}\n参考：{refs_file}")


if __name__ == "__main__":
    main()
