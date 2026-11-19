"""Inventory the real repository and validate white-response uncertainty by placement.
All source measurement files are read-only; only derived output is written.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import statistics
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('repository',type=Path)
parser.add_argument('--output',type=Path,default=ROOT/'measurement-validation')
args=parser.parse_args();repo=args.repository.resolve();out=args.output.resolve()
out.mkdir(parents=True,exist_ok=True);sys.stdout.reconfigure(encoding='utf-8')
revision=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
inventory=[]
for path in sorted(repo.rglob('*.csv')):
    if '.git' in path.parts:continue
    relative=path.relative_to(repo).as_posix()
    source_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    lines=path.read_text(encoding='utf-8-sig',errors='replace').splitlines()
    content=[line for line in lines if line.strip() and not line.lstrip().startswith('#')]
    parsed=list(csv.reader(content))
    header=parsed[0] if parsed else []
    data=parsed[1:] if parsed else []
    malformed=sum(len(row)!=len(header) for row in data)
    if '/simulation/' in relative or relative.startswith('work/motor-ab'):
        category='simulated_or_simulation_derived'
    elif any(word in path.name for word in ['summary','reference','valid','excluded','conditions']):
        category='derived_or_trial_metadata'
    elif 'SurfaceSensors02-white-trial' in path.name:category='physical_white_sensor_placements'
    elif 'SurfaceSensors02-offwhite' in path.name:category='physical_exploratory_coverage_uncertain'
    elif 'telemetry' in path.name or 'wifi联通' in path.name:
        category='physical_motor_or_connectivity_telemetry_not_verified_linefollowing'
    elif relative.startswith('ass1-motors-hbx/') or '/continued-motion/' in relative:
        category='physical_motor_test'
    elif 'odometry' in relative:category='physical_odometry_test_or_derived'
    else:category='unclassified_requires_context'
    inventory.append({'path':relative,'category':category,'rows':len(data),
        'malformed_column_count_rows':malformed,'columns':','.join(header),'sha256':source_hash})
with (out/'repository-data-inventory.csv').open('w',encoding='utf-8',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=list(inventory[0]));writer.writeheader();writer.writerows(inventory)

data_root=repo/'ass1-reflectance-aliiiaowo/data/exercise02'
placements={};source_hashes={}
for trial in [1,2,3]:
    path=data_root/f'SurfaceSensors02-white-trial-{trial}.csv'
    source_hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    with path.open(encoding='utf-8',newline='') as file:rows=list(csv.DictReader(file))
    if len(rows)!=250:raise ValueError('Expected 250 original rows per placement')
    channels={i:[] for i in range(5)}
    for row in rows:
        value=float(row['sensor_reading']);channel=int(row['sensor_num'])
        if not math.isfinite(value) or channel not in channels:raise ValueError('Invalid raw sensor value')
        channels[channel].append(value)
    if any(len(values)!=50 for values in channels.values()):raise ValueError('Incomplete placement')
    placements[trial]=channels

folds=[]
for held in [1,2,3]:
    training=[t for t in [1,2,3] if t!=held]
    for channel in range(5):
        train_medians=[statistics.median(placements[t][channel]) for t in training]
        reference=statistics.median(train_medians)
        within=statistics.median([statistics.stdev(placements[t][channel]) for t in training])
        between=statistics.stdev(train_medians)
        total=math.hypot(within,between)
        held_values=placements[held][channel]
        residuals=[v-reference for v in held_values]
        def nll(sd):return statistics.mean(.5*math.log(2*math.pi*sd*sd)+e*e/(2*sd*sd) for e in residuals)
        def coverage(sd):return sum(abs(e)<=1.96*sd for e in residuals)/len(residuals)
        folds.append({'held_out_placement':held,'channel':channel,'training_reference_us':reference,
            'within_sd_us':within,'between_placement_sd_us':between,
            'course_reference_mae_us':statistics.mean(abs(v-400) for v in held_values),
            'channel_reference_mae_us':statistics.mean(abs(e) for e in residuals),
            'within_only_nll':nll(within),'hierarchical_marginal_nll':nll(total),
            'within_only_95_coverage':coverage(within),'hierarchical_95_coverage':coverage(total)})
with (out/'leave_one_placement_out.csv').open('w',encoding='utf-8',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=list(folds[0]));writer.writeheader();writer.writerows(folds)
metrics={key:statistics.mean(row[key] for row in folds) for key in [
    'course_reference_mae_us','channel_reference_mae_us','within_only_nll',
    'hierarchical_marginal_nll','within_only_95_coverage','hierarchical_95_coverage']}
summary={'repository_revision':revision,'source_files_sha256':source_hashes,
    'independent_placements':3,'folds':3,'channel_folds':15,
    'scores':metrics,'hierarchical_nll_lower':metrics['hierarchical_marginal_nll']<metrics['within_only_nll'],
    'scope':'White-surface static prediction only; same point predictor for the two uncertainty models; no physical line-following validation.',
    'repository_csv_files':len(inventory),
    'formal_physical_line_following_dataset_identified':False}
(out/'validation-summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
report=f'''# 数据核查与留出验证（2026-11-19）

已读取小组 GitHub main 最新提交 `{revision[:7]}`，并对 {len(inventory)} 份 CSV 建立来源、列结构、行数和 SHA-256 清单。
当前提交的任务文档和数据中，尚未识别出带完整测试条件的正式真机循迹圈时/轨迹数据。
现有 motor-ab 目录是仿真结果，电机/里程计测量属于其他测试条件，不能替代真机循迹验证。

## 三次独立白底摆放的留一验证

每次用另外两次摆放估计参数，预测留出的第三次；三个折、五个通道，共 15 个通道折。
每折 50 个连续采样只用于描述预测误差，不当成 50 次独立摆放，也不计算虚假的显著性。

| 指标 | 结果 |
|---|---:|
| 课程固定白底 400 的留出 MAE | {metrics['course_reference_mae_us']:.2f} µs |
| 逐通道白底参考的留出 MAE | {metrics['channel_reference_mae_us']:.2f} µs |
| 只含短时噪声的平均负对数似然 | {metrics['within_only_nll']:.3f} |
| 加入摆放间变化后的平均负对数似然 | {metrics['hierarchical_marginal_nll']:.3f} |
| 只含短时噪声的名义 95% 区间覆盖 | {100*metrics['within_only_95_coverage']:.1f}% |
| 加入摆放间变化后的区间覆盖 | {100*metrics['hierarchical_95_coverage']:.1f}% |

负对数似然越低，表示这批留出读数在预测分布下更合理。两种不确定度模型的点预测相同，
因此它们的 MAE 相同；变化的是跨摆放预测范围，不是通过增大噪声宣称均值更准确。
只有三次摆放，效果仍不稳定，不据此声称普遍的 95% 覆盖或动态循迹拟合成功。

## 对模型的修改依据

将快噪声与慢变化分开：每次采样加短时噪声，每次重新初始化只抽取一次摆放偏移并保持整次运行。
两者幅度分别来自批内 SD 和三次摆放中位数的 SD；独立高斯分量是可检验的简化假设。
摆放偏移可能混合光照、姿态、高度与会话变化，不能把它归因于传感器本身的某个已证实物理机制。

## 真机与仿真差别大时，按这个顺序核查

1. 同车、同赛道、起点朝向、纸面和控制版本；不要用旧几何参数下的仿真去配新版真机。
2. 对齐启动信号、模型/机器人时钟、50 ms 遥测与 10 ms 控制步；检查掉包、重复时间戳和缓存读数。
3. 先比五路读数的白端、黑端、通道顺序和边界时间序列，再决定偏移、响应跨度、饱和或空间足迹。
4. 区分纸面电机负载、动态滞后和里程计误差，不让传感器参数吸收其他子系统的误差。
5. 圈时用一致的 START 定义和独立计时；编码器位姿是估计值，不能兼作同一个模型的独立真值。
6. 留出整次运行或整档速度作验证，不能将同一条连续轨迹随机拆行后宣称独立验证。

原始测量文件全部只读，清单和验证结果均为另外保存的分析产物。
'''
(out/'data-review.md').write_text(report,encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
