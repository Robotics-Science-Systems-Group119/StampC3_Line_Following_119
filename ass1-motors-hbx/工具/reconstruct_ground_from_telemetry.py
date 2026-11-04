"""从 14 列 WiFi 遥测还原 13 列落地死区数据 —— 只用标准库。

脱线采集（option C）拿到的是 publishTelemetry 的 14 列记录：

    timestamp_ms,pose_x,pose_y,pose_theta,left_pwm,right_pwm,
    left_encoder_count,right_encoder_count,surface_0..4,signal

它其实包含了还原所需的一切：
  - left_pwm / right_pwm 给出「哪只轮子、哪个方向、多大 PWM」
  - 编码器计数在 50ms 间隔上的差分就是轮速（和固件里算的是同一件事）
  - 两条命令之间 PWM 归零的那一段就是静止期

输出列与固件 testGroundDeadband() 打印的 13 列完全一致，所以
analyze_ground_deadband.py 可以原样接着读。

**三个和固件原始输出不同的地方（报告里要交代）**

1. **输出里没有 PWM = 0 的行。** 遥测里 PWM=0 和静止期长得一模一样
   （两个通道都是 0），没法区分。噪声地板改由所有静止段的实测漂移估计，
   脚本会把那个数打出来。
2. **rest_settled 是代理值**，不是固件那个「静止 ≥1.0s 且最后 0.5s 计数不变」
   的原生判定 —— 20Hz 采样看不到 10ms 细节。这里用「静止段 ≥ REST_SETTLED_S」。
3. **trial_num 是推出来的**：按每个 (轮子, 方向) 组合出现的次序编号，
   不是固件写入的重复序号。中途中止再重开会导致编号错位，那种情况要另开文件。
"""

import csv
import sys
from pathlib import Path

# Windows 控制台默认是 GBK，输出中文/符号会炸。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE = Path(__file__).resolve().parent.parent   # = ass1-motors-hbx/
DATA = BASE / "数据"

IN_NAME = "motor_exercise03_ground_telemetry.csv"
OUT_NAME = "motor_exercise03_ground_all.csv"

# 与固件 Controller.h 一致：mm_per_count = π × 轮径 / 每转计数
# π × 32 / 358.3 = 0.280578 mm/count
MM_PER_COUNT = 3.141592653589793 * 32.0 / 358.3

# 固件要求静止 ≥1.0s 且最后 0.5s 计数不变，所以最短静止正好是 1.0s。
# 20Hz 遥测里 1.0s 的静止只有 20 行，首尾时间差是 19 × 50ms = 0.95s，
# 所以阈值必须低于 0.95 才不会把「刚好合法的静止」误判成没停稳。
REST_SETTLED_S = 0.9

OUT_HEADER = ("wheel,direction,PWM,trial_num,sample_num,speed_cps,speed_mm_s,"
              "dt_ms,time_ms,encoder_count,other_encoder_count,"
              "rest_residual_counts,rest_settled")


def read_telemetry(path):
    """返回 [(t_ms, left_pwm, right_pwm, left_enc, right_enc, signal), ...]"""
    rows = []
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        for raw in csv.reader(fh):
            if len(raw) < 8:
                continue
            try:
                t = int(round(float(raw[0])))
                lp = int(round(float(raw[4])))
                rp = int(round(float(raw[5])))
                le = int(round(float(raw[6])))
                re = int(round(float(raw[7])))
                sig = int(round(float(raw[13]))) if len(raw) > 13 else 0
            except ValueError:
                continue          # 表头行或半截行
            rows.append((t, lp, rp, le, re, sig))
    return rows


def find_start(rows):
    """返回按下按钮（signal 变 1）之后的第一行下标。"""
    for i, r in enumerate(rows):
        if r[5] == 1:
            return i
    return 0


def segment(rows, start):
    """把扫描切成若干 trial。一个 trial = 同一对非零命令的连续区间。

    同时给出它前面那段静止的起始下标（供算 rest_residual 和 rest_settled）。
    """
    trials = []
    i = start
    n = len(rows)
    while i < n:
        cmd = (rows[i][1], rows[i][2])
        if cmd == (0, 0):
            i += 1
            continue

        j = i
        while j + 1 < n and (rows[j + 1][1], rows[j + 1][2]) == cmd:
            j += 1

        # 往回找这段之前的连续 0/0
        k = i - 1
        rest_start = None
        while k >= start and (rows[k][1], rows[k][2]) == (0, 0):
            rest_start = k
            k -= 1

        trials.append({"first": i, "last": j, "rest_start": rest_start})
        i = j + 1
    return trials


def main():
    in_name = sys.argv[1] if len(sys.argv) > 1 else IN_NAME
    out_name = sys.argv[2] if len(sys.argv) > 2 else OUT_NAME

    src = DATA / in_name
    dst = DATA / out_name

    if not src.exists():
        print(f"找不到 {src}")
        print("先在另一台机器上跑 capture-wifi.ps1 把 14 列遥测抓下来。")
        return 1

    rows = read_telemetry(src)
    if not rows:
        print("文件里没有任何可解析的数据行。")
        return 1

    start = find_start(rows)
    trials = segment(rows, start)

    print(f"输入   : {in_name}")
    print(f"数据行 : {len(rows)}")
    print(f"信号起点: 第 {start} 行" + ("（没有看到 signal=1，按全文件处理）" if start == 0 else ""))
    print(f"扫到   : {len(trials)} 个 trial 段")
    if not trials:
        print("没有识别出任何非零命令段 —— 是不是还没按按钮？")
        return 1
    print()

    # ---- 静止段实测漂移：这是 PWM=0 那一档的替代证据 ----
    rest_speeds = []
    for t in trials:
        if t["rest_start"] is None:
            continue
        a = t["rest_start"]
        b = t["first"] - 1
        if b <= a:
            continue
        dt = (rows[b][0] - rows[a][0]) / 1000.0
        if dt <= 0:
            continue
        which = 3 if rows[t["first"]][1] != 0 else 4
        d = abs(rows[b][which] - rows[a][which])
        rest_speeds.append(d / dt)

    print("--- 静止段实测（PWM = 0 的替代证据）---")
    if rest_speeds:
        print(f"静止段数: {len(rest_speeds)}，最大漂移: {max(rest_speeds):.1f} counts/s")
        print("（固件的 θ_null 会退化成固定值 2.0 计数，因为输出里没有 PWM=0 的行）")
    else:
        print("没找到可用的静止段。")
    print()

    # ---- 还原 ----
    # 推断「第几遍」。固件里 trial_num = 遍数（1..GR_REPEATS），但遥测里没有这个
    # 字段。判据：一个 block 内部 PWM 严格递增（0,5,…,60），所以一旦某个组合又
    # 出现了不大于上次的 PWM，就说明它进了新的一遍。
    last_pwm = {}
    repeat_of_combo = {}

    out_rows = []
    per_combo = {}

    for t in trials:
        i, j = t["first"], t["last"]
        lp, rp = rows[i][1], rows[i][2]
        if lp != 0:
            wheel, cmd, other_idx, enc_idx = "left", lp, 4, 3
        else:
            wheel, cmd, other_idx, enc_idx = "right", rp, 3, 4

        direction = "forward" if cmd > 0 else "reverse"
        magnitude = abs(cmd)

        combo = (wheel, direction)
        if combo not in repeat_of_combo:
            repeat_of_combo[combo] = 1
        elif magnitude <= last_pwm[combo]:
            repeat_of_combo[combo] += 1
        last_pwm[combo] = magnitude
        trial_num = repeat_of_combo[combo]

        # 静止段：时长 + 期间的计数变化
        if t["rest_start"] is not None:
            ra = t["rest_start"]
            rest_dt = (rows[i][0] - rows[ra][0]) / 1000.0
            rest_residual = rows[i][enc_idx] - rows[ra][enc_idx]
            rest_settled = 1 if rest_dt >= REST_SETTLED_S else 0
        else:
            rest_dt = 0.0
            rest_residual = 0
            rest_settled = 0

        per_combo.setdefault(combo, {}).setdefault(magnitude, []).append(None)

        for idx in range(i, j + 1):
            tm = rows[idx][0]
            enc = rows[idx][enc_idx]
            other = rows[idx][other_idx]

            if idx == i:
                # 第一个样本用「命令下达前那一行」做基线
                ref = rows[idx - 1] if idx > 0 else None
            else:
                ref = rows[idx - 1]

            if ref is None:
                dt_ms, speed_cps = 0.0, 0.0
            else:
                dt_ms = float(tm - ref[0])
                speed_cps = ((enc - ref[enc_idx]) / dt_ms * 1000.0) if dt_ms > 0 else 0.0

            out_rows.append([
                wheel, direction, magnitude, trial_num, idx - i + 1,
                f"{speed_cps:.3f}", f"{speed_cps * MM_PER_COUNT:.3f}",
                f"{dt_ms:.1f}", tm, enc, other, rest_residual, rest_settled,
            ])

        # 记录这一轮的整段速度，供预览表
        seg = out_rows[-((j - i) + 1):]
        per_combo[combo][magnitude][-1] = sum(float(r[5]) for r in seg) / len(seg)

    with dst.open("w", newline="", encoding="utf-8") as fh:
        fh.write(OUT_HEADER + "\n")
        for r in out_rows:
            fh.write(",".join(str(x) for x in r) + "\n")

    print(f"--- 已写出 {out_name} ---")
    print(f"行数: {len(out_rows)}")
    print()

    # ---- 预览：每个组合、每个 PWM 的中位速度 ----
    print("--- 预览：各组合的落地速度（counts/s，取各遍中位数）---")
    combos = list(per_combo.keys())
    pwms = sorted({p for c in combos for p in per_combo[c]})
    print(f"{'PWM':>4} " + " ".join(f"{c[0][:1]}/{c[1][:3]:>3}" for c in combos))
    for p in pwms:
        cells = []
        for c in combos:
            vals = [v for v in per_combo[c].get(p, []) if v is not None]
            if not vals:
                cells.append("   -")
            else:
                vals.sort()
                cells.append(f"{vals[len(vals)//2]:>6.0f}")
        print(f"{p:>4} " + " ".join(cells))
    print()
    print("下一步: python analyze_ground_deadband.py " + out_name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
