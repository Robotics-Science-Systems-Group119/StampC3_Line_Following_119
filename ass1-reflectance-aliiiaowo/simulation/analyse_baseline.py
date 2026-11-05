"""Validate the observed 30-second baseline CSV and plot its simulation trajectory."""
from pathlib import Path
import csv
import json
import math
import statistics
from collections import Counter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parent
rows = list(csv.DictReader((ROOT / 'data/baseline-30s.csv').open(encoding='utf-8', newline='')))
times = [int(r['simulation_time_ms']) for r in rows]
if times != list(range(10,30001,10)):
    raise ValueError('Expected 3000 unique 10 ms time steps ending at 30 seconds')
numeric = [{k:float(v) for k,v in r.items()} for r in rows]
if not all(math.isfinite(v) for r in numeric for v in r.values()):
    raise ValueError('Non-finite values in CSV')
mode_counts = Counter(int(r['controller_mode']) for r in rows)
if not set(mode_counts).issubset({0,1,2,3}):
    raise ValueError('Unexpected controller mode')
if not all(int(r['start_signal'])==1 for r in rows):
    raise ValueError('Controller did not remain started')
summary = {'rows':len(rows),'simulation_duration_s':30.0,'fixed_step_ms':10,
           'independent_runs':1,'mode_counts':{str(k):v for k,v in sorted(mode_counts.items())},
           'mode_seconds':{str(k):v*0.01 for k,v in sorted(mode_counts.items())},
           'mode_names':{'0':'WAITING','1':'FOLLOWING','2':'SEARCHING','3':'STOPPED'},
           'final_pose':{k:numeric[-1][k] for k in ['pose_x_mm','pose_y_mm','pose_theta_rad']},
           'left_pwm_range':[min(r['left_pwm'] for r in numeric),max(r['left_pwm'] for r in numeric)],
           'right_pwm_range':[min(r['right_pwm'] for r in numeric),max(r['right_pwm'] for r in numeric)],
           'source':'Processing model execution; not physical-robot measurements',
           'interpretation':'Controller SEARCHING time is a state-machine diagnostic, not externally measured tracking error.'}
(ROOT/'baseline-summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
with Image.open(ROOT/'data/surface.png') as image:
    image = image.convert('RGB')
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),gridspec_kw={'width_ratios':[1.2,1]})
    axes[0].imshow(image,extent=(-75,345,-148.5,148.5),origin='upper')
    axes[0].plot([r['pose_x_mm'] for r in numeric],[r['pose_y_mm'] for r in numeric],color='#0067b1',lw=1.1,label='Simulated trajectory')
    axes[0].scatter([0],[0],marker='o',s=35,color='#159447',label='Initial centre')
    axes[0].scatter([numeric[-1]['pose_x_mm']],[numeric[-1]['pose_y_mm']],marker='x',s=45,color='#c52929',label='30 s centre')
    axes[0].set(xlabel='World x (mm)',ylabel='World y (mm)',title='Latest map; image orientation matches sampling')
    axes[0].set_aspect('equal');axes[0].legend(fontsize=7,loc='lower left')
    seconds=[t/1000 for t in times]
    axes[1].plot(seconds,[r['left_pwm'] for r in numeric],label='Left PWM',lw=.8,color='#c83838')
    axes[1].plot(seconds,[r['right_pwm'] for r in numeric],label='Right PWM',lw=.8,color='#3368c4')
    axes[1].set(xlabel='Simulation time (s)',ylabel='Requested PWM',title='One baseline run; model and controller unchanged')
    axes[1].legend(fontsize=8);axes[1].grid(alpha=.2)
    fig.tight_layout();fig.savefig(ROOT/'baseline-trajectory.png',dpi=170);plt.close(fig)
print(json.dumps(summary,indent=2))
