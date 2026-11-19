"""Summarise recorded sensor-model runs; lap time uses a geometric START gate.

The map centreline is read from the team's fixed A3 geometry, not from odometry
angle alone. These are simulated metrics, not experimental-robot ground truth.
"""
from pathlib import Path
from collections import Counter,defaultdict
import argparse
import csv
import json
import math
import re
import statistics
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding='utf-8')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--runs',type=Path,default=ROOT/'experiments/integrated')
parser.add_argument('--output',type=Path,default=ROOT/'analysis')
args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
LENGTH=440+100*math.pi+30*math.pi+40
MODEL_NAMES={0:'Ideal reference',1:'White offsets',2:'Offsets + fast noise',3:'Hierarchical sensor'}

def clamp(value,low,high):return max(low,min(high,value))

def project(x,y):
    """Exact nearest distance and forward arclength on the six-part centreline."""
    yp=clamp(y,-100,40)
    candidates=[(0.,yp,(-yp if yp<=0 else LENGTH-yp))]
    xp=clamp(x,0,200);candidates.append((xp,-100.,100+xp))
    xp=clamp(x,60,200);candidates.append((xp,100.,300+math.pi*100+200-xp))
    # Right semicircle and upper-left quarter circle. Include both endpoints.
    for cx,cy,radius,low,high,start_s in [(200,0,100,-math.pi/2,math.pi/2,300),
        (60,40,60,math.pi/2,math.pi,440+math.pi*100)]:
        angle=math.atan2(y-cy,x-cx)
        if low>=0 and angle<0:angle+=2*math.pi
        angles=[low,high]
        if low<=angle<=high:angles.append(angle)
        for a in angles:
            candidates.append((cx+radius*math.cos(a),cy+radius*math.sin(a),start_s+radius*(a-low)))
    px,py,progress=min(candidates,key=lambda p:(x-p[0])**2+(y-p[1])**2)
    return math.hypot(x-px,y-py),progress%LENGTH

def percentile(values,p):
    ordered=sorted(values);index=(len(ordered)-1)*p
    lo=int(index);fraction=index-lo
    return ordered[lo]+(ordered[min(lo+1,len(ordered)-1)]-ordered[lo])*fraction

# Independent geometric anchors for the analytic centreline, including its arcs.
for x,y in [(0,0),(0,-100),(200,-100),(300,0),(200,100),(60,100),(0,40)]:
    if project(x,y)[0]>1e-8:raise ValueError('Centreline projection failed at a known point')
if abs(project(100,-90)[0]-10)>1e-8:raise ValueError('Known lateral offset not recovered')

summaries=[];loaded={}
pattern=re.compile(r'sensor(\d)-pwm(\d+)-seed(\d+)\.csv$')
for path in sorted(args.runs.glob('*.csv')):
    match=pattern.fullmatch(path.name)
    if not match:raise ValueError('Unexpected filename '+path.name)
    mode,base,seed=map(int,match.groups())
    with path.open(encoding='utf-8',newline='') as file:
        rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(file)]
    if [int(row['simulation_time_ms']) for row in rows]!=list(range(10,30001,10)):
        raise ValueError('Incomplete or duplicate steps in '+path.name)
    if not all(math.isfinite(v) for row in rows for v in row.values()):
        raise ValueError('Non-finite output in '+path.name)
    if not all(row['start_signal']==1 for row in rows):raise ValueError('Invalid start signal')
    if not all(int(row['controller_mode']) in [0,1,2,3] for row in rows):raise ValueError('Invalid state')
    # All complete laps must pass START downwards after sufficient centreline progress.
    previous_x=previous_y=previous_t=previous_phase=unwrapped=distance=0.
    gate_times=[];errors=[]
    for row in rows:
        x,y,t=row['pose_x_mm'],row['pose_y_mm'],row['simulation_time_ms']/1000
        distance+=math.hypot(x-previous_x,y-previous_y)
        error,phase=project(x,y)
        delta=(phase-previous_phase+LENGTH/2)%LENGTH-LENGTH/2
        unwrapped+=delta
        if previous_y>0>=y:
            fraction=previous_y/(previous_y-y)
            cross_x=previous_x+fraction*(x-previous_x)
            if abs(cross_x)<=30 and unwrapped>=(len(gate_times)+0.9)*LENGTH:
                gate_times.append(previous_t+fraction*(t-previous_t))
        if t>=1:errors.append(error)
        previous_x,previous_y,previous_t,previous_phase=x,y,t,phase
    intervals=[finish-start for start,finish in zip([0.]+gate_times[:-1],gate_times)]
    counts=Counter(int(row['controller_mode']) for row in rows)
    summary={'file':path.name,'sensor_mode':mode,'base_pwm':base,'seed':seed,'rows':len(rows),
        'complete_laps':len(gate_times),'first_lap_time_s':gate_times[0] if gate_times else None,
        'mean_complete_lap_time_s':statistics.mean(intervals) if intervals else None,
        'nominal_track_speed_mm_s':LENGTH/statistics.mean(intervals) if intervals else None,
        'mean_path_speed_mm_s':distance/30,
        'following_s':counts[1]*.01,'searching_s':counts[2]*.01,'stopped_s':counts[3]*.01,
        'body_centre_error_mean_mm':statistics.mean(errors),
        'body_centre_error_p95_mm':percentile(errors,.95),
        'body_centre_outside_half_line_percent':100*sum(e>9.5 for e in errors)/len(errors)}
    summaries.append(summary);loaded[(mode,base,seed)]=rows
model_modes=sorted({row['sensor_mode'] for row in summaries})
expected_runs=21 if model_modes==[0,1,2] else 36 if model_modes==[0,1,2,3] else -1
if len(summaries)!=expected_runs:raise ValueError(f'Incomplete integrated run set: {len(summaries)}')
with (args.output/'run-summary.csv').open('w',encoding='utf-8',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=list(summaries[0]));writer.writeheader();writer.writerows(summaries)

groups=defaultdict(list)
for row in summaries:groups[(row['sensor_mode'],row['base_pwm'])].append(row)
grouped=[]
metrics=['first_lap_time_s','mean_complete_lap_time_s','mean_path_speed_mm_s',
         'body_centre_error_p95_mm','searching_s']
for (mode,base),rows in sorted(groups.items()):
    result={'sensor_mode':mode,'base_pwm':base,'simulation_runs':len(rows)}
    for key in metrics:
        values=[row[key] for row in rows if row[key] is not None]
        result[key+'_mean']=statistics.mean(values) if values else None
        result[key+'_sd']=statistics.stdev(values) if len(values)>1 else None
    grouped.append(result)
(args.output/'group-summary.json').write_text(json.dumps(grouped,indent=2)+'\n',encoding='utf-8')

colours={0:'#6b7280',1:'#1f77b4',2:'#d55e00',3:'#118877'}
fig,axes=plt.subplots(1,3,figsize=(13.2,4.4))
for mode in model_modes:
    group=sorted([row for row in grouped if row['sensor_mode']==mode],key=lambda row:row['base_pwm'])
    for ax,key in zip(axes,['mean_complete_lap_time_s','mean_path_speed_mm_s','body_centre_error_p95_mm']):
        ax.errorbar([row['base_pwm'] for row in group],[row[key+'_mean'] for row in group],
            yerr=[row[key+'_sd'] or 0 for row in group],marker='o',capsize=3,color=colours[mode],label=MODEL_NAMES[mode])
for ax,title,ylabel in zip(axes,['Complete-lap period','Simulated mean path speed','Lateral-error proxy'],
    ['Mean period (s)','Path length / 30 s (mm/s)','Body-centre distance p95 (mm)']):
    ax.set(title=title,xlabel='BASE_PWM (input setting)',ylabel=ylabel,xticks=[45,55,65]);ax.grid(alpha=.2)
axes[0].legend(fontsize=8)
fig.suptitle('Sensor-model sensitivity; team motor and odometry models fixed\n'
    'Stochastic modes: 5 seeded simulations (bars = SD); other modes: 1 deterministic run',fontsize=11)
fig.tight_layout();fig.savefig(args.output/'sensor-model-comparison.png',dpi=170);plt.close(fig)

fig,axes=plt.subplots(1,len(model_modes),figsize=(4.4*len(model_modes),4.4))
with Image.open(ROOT/'DigitalTwin/data/surface.png') as image:
    for ax,mode in zip(axes,model_modes):
        ax.imshow(image.convert('RGB'),extent=(-75,345,-148.5,148.5),origin='upper')
        rows=loaded[(mode,45,11901)]
        ax.plot([r['pose_x_mm'] for r in rows],[r['pose_y_mm'] for r in rows],color=colours[mode],lw=1)
        ax.set(title=MODEL_NAMES[mode],xlabel='World x (mm)',ylabel='World y (mm)');ax.set_aspect('equal')
fig.suptitle('30 s simulated paths, BASE_PWM = 45; same map and initial pose',fontsize=11)
fig.tight_layout();fig.savefig(args.output/'sensor-model-trajectories.png',dpi=170);plt.close(fig)

report=['# 传感器模型仿真结果（2026-11-19）','',
    f'所有结果来自实际执行的 Processing 模型。{len(summaries)} 次集成模型运行，共 {len(summaries)*3000:,} 个 10 ms 模型步。',
    '没有新增真机测量，也没有把随机种子重复当成真机实验。电机与里程计采用小组最新版默认值。','',
    '| 传感器模型 | BASE_PWM | 运行数 | 完整圈平均周期 (s) | 模型平均路径速度 (mm/s) | 中心偏差 p95 (mm) | SEARCHING (s) |',
    '|---|---:|---:|---:|---:|---:|---:|']
for row in grouped:
    report.append('| '+ ' | '.join([MODEL_NAMES[row['sensor_mode']],str(row['base_pwm']),str(row['simulation_runs'])]+
        [f"{row[key+'_mean']:.3f}" if row[key+'_mean'] is not None else '无完整圈' for key in metrics[1:2]+metrics[2:]])+' |')
report.extend(['','指标定义：',
    '- 完整圈：中心从 START 的 y=0 线向下通过，交点 |x|≤30 mm，且沿固定赛道投影的净进度达到至少一圈的 90%。每次过门采用两步间线性插值计时。',
    '- 圈周期：从 t=0 到首次合格过门，以及相邻过门之间的时间；未完成的尾圈不计入。计时来自模型时钟，不使用 Δθ/2π 或路径长度/周长替代完整圈。',
    '- 平均速度：30 秒内模型中心累计路径长度 / 30 秒。BASE_PWM 是输入档位，不是设定的 mm/s。',
    '- CSV 另给 nominal_track_speed_mm_s=中心线周长/完整圈平均周期；与真机只测圈时的实验比较时，两边均使用这个“有效赛道速度”，不要与实际路径速度混用。',
    '- 横向偏差：模型车体中心到 SVG 定义的解析中心线的最近距离，统计 t≥1 s；这是循迹比较代理量，不是真机定位真值。',
    '- 带噪声模型用 5 个不同种子，其 SD 表示假设噪声下的模型变异；确定性模型只运行一次。',
    '- 白底偏移是实测约束；把同一偏移用于其他灰度、把白底噪声用于运动过程是待检验假设。','',
    '![指标比较](sensor-model-comparison.png)','',
    '![同速度档的轨迹](sensor-model-trajectories.png)',''])
(args.output/'results.md').write_text('\n'.join(report),encoding='utf-8')
print('\n'.join(report[:15]))
