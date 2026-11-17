#!/usr/bin/env python3
"""Capture straight-line translation trials over the StampC3 WiFi TCP link.

The robot must be running the WiFi-enabled OdometryTests firmware with the
translation routine active. Connect the computer to the robot's access point
first, then run this script.

Usage:
    python capture_translation_wifi.py
"""

import argparse
import csv
import math
import queue
import socket
import sys
import threading
from datetime import datetime
from pathlib import Path

SUMMARY_FIELDS = [
    "saved_at", "file", "test_name", "trial_num", "commanded", "helper_status",
    "role", "surface", "r_left_used_mm", "r_right_used_mm", "b_used_mm", "cpr",
    "x_initial_mm", "x_final_mm", "dx_est_mm", "dy_est_mm", "dtheta_est_rad",
    "d_actual_mm", "r_new_mm", "dtheta_actual_rad", "b_new_mm", "note",
]


def parse_args():
    parser = argparse.ArgumentParser(description="Capture translation trials over WiFi")
    parser.add_argument("--host", default="192.168.4.1")
    parser.add_argument("--port", type=int, default=80)
    parser.add_argument("--role", default="calibration",
                        choices=["calibration", "holdout", "pilot"])
    parser.add_argument("--surface", default="A3 test sheet on desk")
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data"))
    return parser.parse_args()


def reader(sock, lines):
    buffer = b""
    while True:
        try:
            data = sock.recv(4096)
        except OSError:
            lines.put(None)
            return
        if not data:
            lines.put(None)
            return
        buffer += data
        while b"\n" in buffer:
            raw, buffer = buffer.split(b"\n", 1)
            lines.put(raw.decode("utf-8", errors="replace").strip())


def ask_number(prompt):
    while True:
        text = input(prompt).strip()
        if text == "":
            return None
        try:
            return float(text)
        except ValueError:
            print("  请输入数字，或直接回车跳过。")


def finish_trial(header, rows, end_fields, args, out_dir):
    trial_num = int(end_fields[1]) if len(end_fields) > 1 else 0
    status_code = int(end_fields[2]) if len(end_fields) > 2 else -1
    r_left = float(end_fields[3]) if len(end_fields) > 3 else float("nan")
    r_right = float(end_fields[4]) if len(end_fields) > 4 else float("nan")
    b_used = float(end_fields[5]) if len(end_fields) > 5 else float("nan")
    status = {
        0: "idle", 1: "running", 2: "complete", 3: "timeout", 4: "cancelled",
        254: "never_started", 255: "start_rejected",
    }.get(status_code, str(status_code))
    if not rows:
        print("  这次试验没有收到数据行，跳过保存。")
        return

    test_name = rows[0][0]
    commanded = float(rows[0][2])
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    file_name = f"{test_name}_trial{trial_num:03d}_{commanded:+g}_{stamp}.csv"
    with open(out_dir / file_name, "w", newline="", encoding="utf-8") as f:
        f.write(header + "\n")
        csv.writer(f).writerows(rows)

    x0, y0, th0 = float(rows[0][6]), float(rows[0][7]), float(rows[0][8])
    x1, y1, th1 = float(rows[-1][6]), float(rows[-1][7]), float(rows[-1][8])
    dx, dy, dth = x1 - x0, y1 - y0, th1 - th0
    print(f"\n■ 试验 {trial_num} 结束（{status}），{len(rows)} 行 → {file_name}")
    print(f"  里程计：Δx = {dx:.2f} mm，Δy = {dy:.2f} mm，Δθ = {dth:.4f} rad")
    if status != "complete":
        print("  ⚠ 动作助手没有正常完成，这次建议标记为排除。")

    row = {k: "" for k in SUMMARY_FIELDS}
    row.update({
        "saved_at": stamp, "file": file_name, "test_name": test_name,
        "trial_num": trial_num, "commanded": commanded, "helper_status": status,
        "role": args.role, "surface": args.surface,
        "r_left_used_mm": r_left, "r_right_used_mm": r_right, "b_used_mm": b_used,
        "cpr": 358.3, "x_initial_mm": x0, "x_final_mm": x1,
        "dx_est_mm": round(dx, 3), "dy_est_mm": round(dy, 3),
        "dtheta_est_rad": round(dth, 5),
    })

    d_actual = ask_number("  实测位移（mm，前进为正、后退为负；直接回车=暂不填）: ")
    if d_actual is not None:
        row["d_actual_mm"] = d_actual
        r_old = (r_left + r_right) / 2.0
        if abs(dx) > 1e-9:
            r_new = r_old * d_actual / dx
            row["r_new_mm"] = round(r_new, 4)
            print(f"  → 这次试验算出 r_new = {r_new:.3f} mm")
    row["note"] = input("  备注（可选，如：轨迹偏右/打滑/放车时碰到了；回车跳过）: ").strip()

    summary_path = out_dir / "trial_summary.csv"
    new_file = not summary_path.exists()
    with open(summary_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    print(f"  已记录到 {summary_path.name}。把车放回起点，按按钮开始下一次。\n")


def main():
    args = parse_args()
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        sock = socket.create_connection((args.host, args.port), timeout=5.0)
    except OSError as exc:
        print(f"连不上 {args.host}:{args.port}：{exc}")
        print("先确认电脑已连到小车的 WiFi 热点，并且固件正在运行。")
        sys.exit(1)

    sock.settimeout(None)
    lines = queue.Queue()
    threading.Thread(target=reader, args=(sock, lines), daemon=True).start()
    print(f"已连接 {args.host}:{args.port}，数据保存到 {out_dir}（role = {args.role}）")
    print("车放起点，前端对准直线起点；按小车按钮开始，每次走 100 mm。")
    print("停稳后用尺子量实际位移，输入脚本；Ctrl+C 退出。\n")

    header, rows, in_trial = None, [], False
    try:
        while True:
            line = lines.get()
            if line is None:
                print("TCP 连接断开了，程序退出。")
                break
            if line.startswith("test_name,"):
                header, rows, in_trial = line, [], True
                print("▶ 试验开始……", flush=True)
            elif line.startswith("# trial_end") and in_trial:
                in_trial = False
                finish_trial(header, rows, line[2:].split(","), args, out_dir)
            elif in_trial:
                fields = line.split(",")
                if len(fields) == 9:
                    rows.append(fields)
    except KeyboardInterrupt:
        print("\n已退出。")
    finally:
        sock.close()


if __name__ == "__main__":
    main()
