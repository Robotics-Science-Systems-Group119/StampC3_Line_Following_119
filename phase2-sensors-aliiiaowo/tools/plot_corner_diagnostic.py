"""Show the measured model centre and DN3 sample-point traces independently."""
from pathlib import Path
import ast
import csv
import json
import math
import statistics
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
module=ast.parse((ROOT/'tools/analyse_sensor_experiments.py').read_text(encoding='utf-8'))
definitions=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in ['clamp','project','percentile']]
scope={'math':math,'LENGTH':480+130*math.pi}
exec(compile(ast.Module(body=definitions,type_ignores=[]),'<geometry>','exec'),scope)
project=scope['project'];percentile=scope['percentile']
rows=list(csv.DictReader((ROOT/'evidence/sensor-ui-30s.csv').open(encoding='utf-8')))
body_x=[float(r['pose_x_mm']) for r in rows];body_y=[float(r['pose_y_mm']) for r in rows]
sensor_x=[float(r['sensor_pose_x_mm'])+45*math.cos(float(r['sensor_pose_theta_rad'])) for r in rows]
sensor_y=[float(r['sensor_pose_y_mm'])+45*math.sin(float(r['sensor_pose_theta_rad'])) for r in rows]
fig,axes=plt.subplots(1,2,figsize=(11.2,4.7))
with Image.open(ROOT/'DigitalTwin/data/surface.png') as image:
    for ax in axes:
        ax.imshow(image.convert('RGB'),extent=(-75,345,-148.5,148.5),origin='upper')
        ax.plot(body_x,body_y,color='#008bd0',lw=1.25,label='Body centre')
        ax.plot(sensor_x,sensor_y,color='#00a050',lw=.9,label='DN3 sensing point')
        ax.set(xlabel='World x (mm)',ylabel='World y (mm)');ax.set_aspect('equal');ax.legend(fontsize=8)
axes[0].set_title('Actual recorded GUI run; sensor 45 mm ahead')
axes[1].set(xlim=(-25,85),ylim=(-125,-35),title='Lower-left corner: centre and sensing point differ')
fig.tight_layout();fig.savefig(ROOT/'corner-check/body-vs-dn3.png',dpi=180);plt.close(fig)
summary=json.loads((ROOT/'corner-check/controller-sweep-summary.json').read_text(encoding='utf-8'))
baseline=summary['baseline']
grid=list(csv.DictReader((ROOT/'corner-check/controller-sweep.csv').open(encoding='utf-8')))
gain3=next(r for r in grid if float(r['gain'])==.03 and float(r['slowdown'])==0)
text=f'''# 左下角蓝线为何不贴黑线

蓝线是车体中心，绿色是 DN3 实际采样点；两者相距约 45 mm。黑线宽 19 mm，左下为直角。
用前置传感器循迹时，车体中心内切不自动等于传感器模型错误，也不能通过挪动传感器坐标去消除图上的偏差。

![车体中心与采样点](body-vs-dn3.png)

原控制器、一个种子、PWM45 的记录：左下角区域（x −30～90、y −130～−40 mm）
车体中心偏差 p95 为 {baseline['bottom_left_body_p95_mm']:.2f} mm；
全程 FOLLOWING 状态下 DN3 到中心线距离 p95 为 {baseline['dn3_following_p95_mm']:.2f} mm，
小于黑线半宽 9.5 mm。这两个统计范围不同，不能直接相减解释为改善量。

## 控制器优化对照

独立试验副本测试了 6 档增益 × 4 档拐弯减速，共 24 个组合。
传感器、电机、里程计、地图、起点不变，全部使用相同种子；没有修改交付主工程的控制器。

| 设置 | 全程车体偏差 p95 | FOLLOWING 时 DN3 偏差 p95 | SEARCHING 时间 |
|---|---:|---:|---:|
| 原增益 0.01、不减速 | {baseline['body_p95_mm']:.2f} mm | {baseline['dn3_following_p95_mm']:.2f} mm | {baseline['searching_s']:.2f} s |
| 增益 0.03、不减速 | {float(gain3['body_p95_mm']):.2f} mm | {float(gain3['dn3_following_p95_mm']):.2f} mm | {float(gain3['searching_s']):.2f} s |

增益 0.03 可使传感器更贴线，却使车体中心偏差更大，说明“让蓝线贴地图”和“让传感器贴线”并非同一目标。
在同时约束全程车体偏差、不损失超过 10% 路径速度和不进入停止状态的条件下，
没有找到优于原设置的组合，所以保留原控制器，没有把单一种子的调参结果当成已验证改进。

这不是不能继续改，而是需要先明确评价点：若要求车体中心走线，控制目标与前置传感器的几何关系要重新设计；
若仍是现有循迹任务，应结合 DN3 轨迹、恢复状态、圈时和独立真机记录判断。
这组控制器对照属于额外诊断，不与传感器参数拟合混为一谈。
'''
(ROOT/'corner-check/README.md').write_text(text,encoding='utf-8')
print('Saved corner diagnostic figure and controlled comparison.')
