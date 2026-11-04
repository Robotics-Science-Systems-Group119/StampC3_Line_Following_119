"""练习 3-G（落地死区）本地预检 —— 只用标准库。

读 testGroundDeadband() 抓的那份 CSV，逐个 (wheel, direction) 组合复算
「死区在哪」，并给出和空载数据的对比。

判定规则**直接 import 自 analyze_deadband.py**。两边的「算不算动」必须是
同一套标准 —— 否则落地 vs 空载的对比是拿两把尺子量，结论没有意义。

用途：
  1. 硬校验（rest_settled、dt_ms、四组合是否齐全）
  2. 每个组合各自的死区区间
  3. 直接回答两个工程问题：BASE_PWM 45 和恢复动作的 ±35 在落地后还能不能动
  4. 有练习 3 的空载文件时，逐档对比 left/forward

用法：
  & python.exe -I analyze_ground_deadband.py [CSV 文件名]
  不给参数就用 GROUND_NAME。
"""

import sys
from collections import defaultdict
from pathlib import Path

# 判定规则复用练习 3 的脚本：同一套 STALL/TWITCH/CREEP/SUSTAINED 逻辑。
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_deadband import (  # noqa: E402
    DATA,
    THETA_SPEED_CPS,
    classify,
    load,
    trial_metrics,
    NULL_MARGIN,
)

# Windows 控制台默认是 GBK，输出中文/符号会炸。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

GROUND_NAME = "motor_exercise03_ground_all.csv"
AIRBORNE_NAME = "motor_exercise03_left_fwd.csv"

# 循迹固件里的控制常量（StampC3_Template/Controller.h）。
# 这份脚本存在的全部理由，就是回答这两个数落地后还成不成立。
BASE_PWM = 45        # 循迹常态速度
RECOVERY_PWM = 35    # 脱线后原地找回，左右反号


def combo_label(wheel, direction):
    return f"{wheel}/{direction}"


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else GROUND_NAME
    path = DATA / name

    if not path.exists():
        print(f"找不到 {path}")
        print()
        print("先跑 testGroundDeadband() 抓数据：")
        print('  .\\capture-serial.ps1 -Port COM3 -Seconds 1200 '
              f'-OutFile 数据\\{name} `')
        print('    -ExpectedHeader "wheel,direction,PWM,trial_num,sample_num,speed_cps,'
              'speed_mm_s,dt_ms,time_ms,encoder_count,other_encoder_count,'
              'rest_residual_counts,rest_settled"')
        return 1

    rows = load(path)

    print(f"文件     : {name}")
    print(f"数据行   : {len(rows)}")
    print(f"列名     : {', '.join(rows[0].keys())}")
    print()

    # ---- 硬校验 ----
    dts = [r["dt_ms"] for r in rows]
    unsettled = sum(1 for r in rows if r["rest_settled"] == 0)
    slow = sum(1 for d in dts if d > 55)

    print("--- 硬校验 ---")
    print(f"rest_settled = 0 的轮次 : {unsettled}"
          f"{'  [WARN] 有轮次没停稳，该档结论要打折' if unsettled else '  [OK]'}")
    print(f"dt_ms 中位数            : {sorted(dts)[len(dts) // 2]:.1f}")
    print(f"dt_ms > 55ms 的样本     : {slow}"
          f"{'  [WARN] 抓取被拖慢了' if slow else '  [OK]'}")
    print()

    # ---- 逐轮组装 ----
    grouped = defaultdict(list)
    for r in rows:
        grouped[(r["wheel"], r["direction"], r["PWM"], r["trial_num"])].append(r)
    for k in grouped:
        grouped[k].sort(key=lambda s: s["sample_num"])

    combos = sorted({(r["wheel"], r["direction"]) for r in rows})
    print(f"覆盖的组合 : {[combo_label(*c) for c in combos]}  （应为 4 个）")
    if len(combos) != 4:
        print("[WARN] 组合不全，下面的对比只覆盖到跑过的那几个")
    print()

    # ---- 噪声地板：所有 PWM=0 的轮次合起来 ----
    null_trials = [trial_metrics(v) for k, v in grouped.items() if k[2] == 0]
    if null_trials:
        theta_null = max(abs(m["c_total"]) for m in null_trials) + NULL_MARGIN
        print("--- 噪声地板（PWM = 0 轮次实测）---")
        print(f"n = {len(null_trials)}，最大 |C_total| = "
              f"{max(abs(m['c_total']) for m in null_trials):.1f}，"
              f"θ_null = {theta_null:.1f} 计数")
    else:
        theta_null = NULL_MARGIN
        print("--- 噪声地板 ---")
        print("[WARN] 数据里没有 PWM = 0 的轮次，θ_null 退化为固定值 %.1f" % theta_null)
    print()

    # ---- 每个组合各自的死区 ----
    verdict = {}
    for combo in combos:
        label = combo_label(*combo)
        print(f"===== {label} =====")
        print(f"{'PWM':>4} {'n':>2} {'STALL':>5} {'TWIT':>4} {'CREEP':>5} {'SUST':>4} "
              f"{'p_sust':>6} {'中位晚段速度':>12} {'最大':>8}")

        zero, full = [], []
        for pwm in sorted({k[2] for k in grouped if (k[0], k[1]) == combo}):
            trials = [trial_metrics(v) for k, v in grouped.items()
                      if (k[0], k[1], k[2]) == (combo[0], combo[1], pwm)]
            cls = [classify(m, theta_null, THETA_SPEED_CPS) for m in trials]
            n = len(cls)
            n_sust = cls.count("SUSTAINED")
            v_late = sorted(m["v_late"] for m in trials)
            top = max(s["speed_cps"] for k, v in grouped.items()
                      if (k[0], k[1], k[2]) == (combo[0], combo[1], pwm) for s in v)

            if n_sust == 0:
                zero.append(pwm)
            if n_sust == n:
                full.append(pwm)

            median_v = v_late[len(v_late) // 2] if v_late else 0.0
            print(f"{pwm:>4} {n:>2} {cls.count('STALL'):>5} {cls.count('TWITCH'):>4} "
                  f"{cls.count('CREEP'):>5} {n_sust:>4} {n_sust / n:>6.2f} "
                  f"{median_v:>12.1f} {top:>8.1f}")

        verdict[combo] = {
            "zero_max": max(zero) if zero else None,
            "full_min": min(full) if full else None,
        }
        lo = max(zero) if zero else None
        hi = min(full) if full else None
        if lo is not None and hi is not None and lo < hi:
            print(f"→ 死区区间 ({lo}, {hi}]")
        elif lo is None:
            print("→ 没有任何一档做到 0/5，最低档就已经能动")
        else:
            print(f"→ 到 {lo} 还是 0/5，但没有更高档做到全动（数据不够宽？）")
        print()

    # ---- 结论：控制常量还成不成立 ----
    print("===== 对循迹固件意味着什么 =====")
    print(f"BASE_PWM = {BASE_PWM}（循迹常态），RECOVERY = ±{RECOVERY_PWM}（脱线原地转）")
    print()
    print(f"{'组合':>14} {'45 的 p_sust':>14} {'35 的 p_sust':>14} {'判定':>10}")

    warnings = []
    for combo in combos:
        label = combo_label(*combo)
        probs = {}
        for pwm in (BASE_PWM, RECOVERY_PWM):
            trials = [trial_metrics(v) for k, v in grouped.items()
                      if (k[0], k[1], k[2]) == (combo[0], combo[1], pwm)]
            if not trials:
                probs[pwm] = None
                continue
            cls = [classify(m, theta_null, THETA_SPEED_CPS) for m in trials]
            probs[pwm] = cls.count("SUSTAINED") / len(cls)

        p45, p35 = probs[BASE_PWM], probs[RECOVERY_PWM]
        if p45 is None or p35 is None:
            note = "缺档"
        elif p45 < 1.0 or p35 < 1.0:
            note = "有风险"
            warnings.append((label, p45, p35))
        else:
            note = "OK"

        fmt = lambda p: "  -  " if p is None else f"{p:>5.2f}"
        print(f"{label:>14} {fmt(p45):>14} {fmt(p35):>14} {note:>10}")
    print()

    if warnings:
        print("[WARN] 下面这些组合里，固件用的 PWM 没有做到每次都起转：")
        for label, p45, p35 in warnings:
            print(f"       {label}: p_sust(45) = {p45:.2f}，p_sust(35) = {p35:.2f}")
        print("       → 仿真里这两条命令永远成功（MotorsModel 没有死区），")
        print("         所以这正好是一个可预测、可验证的真机—仿真差异。")
    else:
        print("[OK] 每个组合在 45 和 35 上都做到了 5/5 起转。")
        print("     → 固件的控制常量在落地后仍然成立，死区不是 Phase 2 的瓶颈。")
    print()

    print("⚠️ 注意：本测试每次只驱动一个轮子，恢复动作是左右反号同时驱动的原地转。")
    print("   所以这里给的是单轮的证据，不是那个动作本身的直接测量。")
    print()

    # ---- 和空载对比（如果练习 3 的文件在）----
    airborne_path = DATA / AIRBORNE_NAME
    if not airborne_path.exists():
        print(f"（没有 {AIRBORNE_NAME}，跳过落地 vs 空载对比）")
        return 0

    air_rows = load(airborne_path)
    air_grouped = defaultdict(list)
    for r in air_rows:
        air_grouped[(r["wheel"], r["direction"], r["PWM"], r["trial_num"])].append(r)
    for k in air_grouped:
        air_grouped[k].sort(key=lambda s: s["sample_num"])

    air_null = [trial_metrics(v) for k, v in air_grouped.items() if k[2] == 0]
    air_theta = (max(abs(m["c_total"]) for m in air_null) + NULL_MARGIN) if air_null else theta_null

    print(f"===== 落地 vs 空载（只比 left/forward，空载只测了这一组）=====")
    print(f"空载 θ_null = {air_theta:.1f}，落地 θ_null = {theta_null:.1f}")
    print()
    print(f"{'PWM':>4} {'空载 p_sust':>12} {'落地 p_sust':>12} "
          f"{'空载中位速度':>13} {'落地中位速度':>13} {'速度比':>8}")

    for pwm in sorted({r["PWM"] for r in air_rows}):
        def prob(grouped_, theta):
            trials = [trial_metrics(v) for k, v in grouped_.items()
                      if (k[0], k[1], k[2]) == ("left", "forward", pwm)]
            if not trials:
                return None, None
            cls = [classify(m, theta, THETA_SPEED_CPS) for m in trials]
            v = sorted(m["v_late"] for m in trials)
            return cls.count("SUSTAINED") / len(cls), (v[len(v) // 2] if v else 0.0)

        p_air, v_air = prob(air_grouped, air_theta)
        p_gnd, v_gnd = prob(grouped, theta_null)
        if p_air is None or p_gnd is None:
            continue

        ratio = (v_gnd / v_air) if v_air else float("nan")
        print(f"{pwm:>4} {p_air:>12.2f} {p_gnd:>12.2f} "
              f"{v_air:>13.1f} {v_gnd:>13.1f} {ratio:>8.2f}")

    print()
    print("速度比 < 1 表示落地更慢（负载）。只统计了同 PWM 下两边都跑过的档位。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
