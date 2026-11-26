#!/usr/bin/env python3
"""Record line-following telemetry for the odometry lap test and mark each lap.

Usage (Terminal):
    python3 ~/Documents/Arduino/OdometryTests/tools/lap_capture.py            # robot WiFi (myAP)
    python3 ~/Documents/Arduino/OdometryTests/tools/lap_capture.py --serial   # USB cable
The WiFi mode keeps retrying until the robot answers, so it can be started
before or after the Mac joins myAP.
Press Enter each time the front of the robot crosses the START line.
Type q and press Enter to stop. Rows and marks are written to disk as they arrive.
"""

import argparse
import csv
import glob
import socket
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

FIELDS = ["timestamp_ms", "x_mm", "y_mm", "theta_rad", "left_pwm", "right_pwm",
          "left_count", "right_count", "dn1", "dn2", "dn3", "dn4", "dn5", "signal"]
FRESH_DATA_S = 1.0
SILENCE_RECONNECT_S = 3.0


# Parse command-line options
def parse_args():
    parser = argparse.ArgumentParser(description="Log telemetry for the odometry lap test")
    parser.add_argument("--host", default="192.168.4.1", help="robot WiFi address")
    parser.add_argument("--tcp-port", type=int, default=80, help="robot WiFi TCP port")
    parser.add_argument("--serial", action="store_true", help="read the USB serial port instead of WiFi")
    parser.add_argument("--port", help="serial port, e.g. /dev/cu.usbserial-XXXX")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--note", default="", help="free text saved with the first mark")
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data" / "lap_test"))
    return parser.parse_args()


# Find the robot's USB serial port
def find_port(requested):
    if requested:
        return requested
    ports = sorted(glob.glob("/dev/cu.usbserial-*") + glob.glob("/dev/cu.wchusbserial*"))
    if not ports:
        print("没找到小车的串口。插好 USB 线再试，或者用 --port 指定。")
        sys.exit(1)
    return ports[0]


# Keep only complete 14-column telemetry lines
def parse_line(text):
    fields = text.strip().split(",")
    if len(fields) != len(FIELDS) or not fields[0].isdigit():
        return None
    return fields


class Recorder:
    """Shared state; writes rows and marks to disk as soon as they arrive."""

    # Set up the output paths and counters
    def __init__(self, out_dir, stamp, source, note):
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.data_path = out_dir / f"lap_run_{stamp}.csv"
        self.marks_path = out_dir / f"lap_run_{stamp}_marks.csv"
        self.source, self.note = source, note
        self.data_file = self.data_writer = None
        self.marks_file = self.marks_writer = None
        self.n_rows = self.n_marks = 0
        self.last_row, self.last_row_time = None, 0.0
        self.last_flush = 0.0
        self.connected = False
        self.closed = False

    # Save one telemetry row (the data file is created on the first row)
    def add_row(self, fields):
        now = time.time()
        with self.lock:
            if self.closed:
                return
            if self.data_file is None:
                self.data_file = open(self.data_path, "w", newline="")
                self.data_writer = csv.writer(self.data_file)
                self.data_writer.writerow(["host_time_s"] + FIELDS)
            if self.last_row is not None and int(fields[0]) + 1000 < int(self.last_row[0]):
                print("  ⚠ 小车好像重启了（时间戳从头开始）。建议输入 q 结束这一轮，再重新开一轮。")
            self.data_writer.writerow([f"{now:.3f}"] + fields)
            self.n_rows += 1
            self.last_row, self.last_row_time = fields, now
            if now - self.last_flush > 1.0:
                self.data_file.flush()
                self.last_flush = now

    # Save one lap mark, but only while telemetry is arriving
    def add_mark(self, text):
        now = time.time()
        with self.lock:
            if self.closed or now - self.last_row_time > FRESH_DATA_S:
                return None
            if self.marks_file is None:
                self.marks_file = open(self.marks_path, "w", newline="")
                self.marks_writer = csv.writer(self.marks_file)
                self.marks_writer.writerow(["mark", "host_time_s", "source", "note"])
            self.n_marks += 1
            run_note = self.note if self.n_marks == 1 else ""
            note = " ".join(s for s in (run_note, text) if s)
            self.marks_writer.writerow([self.n_marks, f"{now:.3f}", self.source, note])
            self.marks_file.flush()
            return self.n_marks

    # Close both files
    def close(self):
        with self.lock:
            self.closed = True
            for f in (self.data_file, self.marks_file):
                if f is not None:
                    f.close()


# Read telemetry over WiFi, retrying and reconnecting until the user stops
def tcp_reader(host, port, rec):
    waited_since, last_hint = time.time(), 0.0
    while not rec.stop.is_set():
        try:
            sock = socket.create_connection((host, port), timeout=2)
        except OSError as exc:
            now = time.time()
            if now - last_hint >= 5:
                print(f"  …等待小车（已等 {now - waited_since:.0f} s）：电脑 Wi-Fi 要连 myAP，小车要开机。[{exc}]")
                last_hint = now
            rec.stop.wait(1.0)
            continue
        with rec.lock:
            rec.connected = True
        print(f"  ✓ 已连上 {host}:{port}，开始记录。")
        sock.settimeout(0.5)
        buffer, last_data = b"", time.time()
        while not rec.stop.is_set():
            try:
                chunk = sock.recv(4096)
            except socket.timeout:
                if time.time() - last_data > SILENCE_RECONNECT_S:
                    break
                continue
            except OSError:
                break
            if not chunk:
                break
            last_data = time.time()
            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                fields = parse_line(line.decode(errors="ignore"))
                if fields:
                    rec.add_row(fields)
        sock.close()
        with rec.lock:
            rec.connected = False
        if not rec.stop.is_set():
            print("  ⚠ 和小车的 WiFi 连接断了，正在自动重连……")
            waited_since, last_hint = time.time(), time.time()


# Read telemetry from the robot over the USB serial port
def serial_reader(port, baud, rec):
    try:
        import serial
    except ImportError:
        print("缺少 pyserial，请先运行： python3 -m pip install pyserial （按回车退出）")
        rec.stop.set()
        return
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = port, baud, 0.5
    ser.dtr = False
    ser.rts = False
    try:
        ser.open()
    except serial.SerialException as exc:
        print(f"打不开串口 {port}：{exc}。先关掉 Arduino IDE 的串口监视器。（按回车退出）")
        rec.stop.set()
        return
    with rec.lock:
        rec.connected = True
    while not rec.stop.is_set():
        fields = parse_line(ser.readline().decode(errors="ignore"))
        if fields:
            rec.add_row(fields)
    ser.close()


# Print a short status line every two seconds while connected
def status_printer(rec):
    while not rec.stop.wait(2.0):
        with rec.lock:
            connected, n, last, marks = rec.connected, rec.n_rows, rec.last_row, rec.n_marks
        if not connected:
            continue
        if last is None:
            print("  已连接，等数据……")
            continue
        theta_deg = float(last[3]) * 57.29578
        hint = "  ← 还没开始：按 StampC3 上的按钮" if last[13] == "0" else ""
        print(f"  已收到 {n} 行；θ = {theta_deg:.1f}°；已标记 {marks} 次{hint}")


def main():
    args = parse_args()
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    # Choose the telemetry source
    if args.serial:
        port = find_port(args.port)
        source = f"serial {port}"
        reader, reader_args = serial_reader, (port, args.baud)
    else:
        source = f"wifi {args.host}:{args.tcp_port}"
        reader, reader_args = tcp_reader, (args.host, args.tcp_port)
    rec = Recorder(out_dir, stamp, source, args.note)

    # Start reading telemetry and printing status in the background
    threading.Thread(target=reader, args=reader_args + (rec,), daemon=True).start()
    threading.Thread(target=status_printer, args=(rec,), daemon=True).start()
    print(f"启动（{source}）。连上后：按小车按钮开始循迹；车头每经过 START 线按一次回车；输入 q 回车结束。")

    # Record a lap mark for every Enter press until q
    try:
        while not rec.stop.is_set():
            entry = sys.stdin.readline()
            if rec.stop.is_set() or entry == "" or entry.strip().lower() == "q":
                break
            n = rec.add_mark(entry.strip())
            if n is None:
                print("  ✗ 现在没有收到小车数据，这次回车没记。")
            else:
                print(f"  ● 第 {n} 次经过 START（已完成 {n - 1} 圈）")
    except KeyboardInterrupt:
        pass
    rec.stop.set()
    time.sleep(0.6)
    rec.close()

    # Report what was saved
    if rec.n_rows == 0:
        print("\n没有收到任何数据，没有保存文件。")
        return
    print(f"\n已保存 {rec.n_rows} 行 → {rec.data_path}")
    if rec.n_marks:
        print(f"已保存 {rec.n_marks} 个圈标记（{rec.n_marks - 1} 圈）→ {rec.marks_path.name}")
    else:
        print("没有圈标记。")


if __name__ == "__main__":
    main()
