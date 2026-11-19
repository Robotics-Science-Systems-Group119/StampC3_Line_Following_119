"""Test gain/corner slowdown separately from sensor calibration.

Writes trial copies only. The delivered team's main controller stays unchanged.
"""
from pathlib import Path
import argparse
import csv
import importlib.util
import math
import os
import shutil
import statistics
import subprocess
import json

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--work',type=Path,required=True)
parser.add_argument('--processing-home',type=Path,default=Path('C:/Program Files/Processing'))
args=parser.parse_args();work=args.work.resolve()
if work.exists():raise SystemExit('Choose a fresh work folder')
sketch=work/'CornerHarness';sketch.mkdir(parents=True)
files=['Controller.pde','RobotSimulation.pde','OdometryModel.pde','OdometryCalibration.pde',
       'MotorsModel.pde','TaskTimer.pde','SurfaceSensorModel.pde','SurfaceSensorCalibration.pde']
for name in files:shutil.copy2(ROOT/'DigitalTwin'/name,sketch/name)
controller=sketch/'Controller.pde'
text=controller.read_text(encoding='utf-8').replace('final float BASE_PWM = 45;','float BASE_PWM = 45;')
text=text.replace('final float LINE_FOLLOW_GAIN = 0.01;','float LINE_FOLLOW_GAIN = 0.01;\n  float CORNER_SLOWDOWN = 0;')
anchor='robot.setMotorPWM(BASE_PWM - turn, BASE_PWM + turn);'
if text.count(anchor)!=1:raise ValueError('Unexpected controller command path')
text=text.replace(anchor,'float forward = max(30.0, BASE_PWM - CORNER_SLOWDOWN * abs(turn));\n    robot.setMotorPWM(forward - turn, forward + turn);')
controller.write_text(text,encoding='utf-8')
harness=(ROOT/'tools/SensorABHarness.pde').read_text(encoding='utf-8').replace('SensorABHarness','CornerHarness')
start=harness.index('void runSuite(');end=harness.index('void runOne(',start)
suite='''float selectedGain=0.01, selectedSlowdown=0;
void runSuite(String[] args) throws Exception {
  PImage mapImage=loadImage(args[0]);
  java.io.File output=new java.io.File(args[1]);
  float[] gains={0.005,0.0075,0.01,0.015,0.02,0.03};
  float[] slows={0,0.25,0.5,0.75};
  for (float gain:gains) for (float slowdown:slows) {
    selectedGain=gain;selectedSlowdown=slowdown;
    java.io.File folder=new java.io.File(output,"g"+gain+"-s"+slowdown);folder.mkdir();
    runOne(mapImage,folder,45,3,11901L);
  }
}

'''
harness=harness[:start]+suite+harness[end:]
harness=harness.replace('controller.BASE_PWM=basePwm;',
    'controller.BASE_PWM=basePwm;\n  controller.LINE_FOLLOW_GAIN=selectedGain;\n  controller.CORNER_SLOWDOWN=selectedSlowdown;')
(sketch/'CornerHarness.pde').write_text(harness,encoding='utf-8')
raw=work/'raw';raw.mkdir()
home=args.processing_home.resolve();java=home/'app/resources/jdk/bin/java.exe'
build=work/'build';cp=str(home/'app/*')
commands=[[str(java),f'-Dcompose.application.resources.dir={home / "app/resources"}','-cp',cp,
    'processing.mode.java.Commander',f'--sketch={sketch}',f'--output={build}','--build'],
    [str(java),'-Djava.awt.headless=true','-cp',str(build)+os.pathsep+cp,'CornerHarness',
     str(ROOT/'DigitalTwin/data/surface.png'),str(raw),'false']]
for command in commands:
    result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)

# Import the already tested analytic geometry without running its CLI analysis.
import ast
module=ast.parse((ROOT/'tools/analyse_sensor_experiments.py').read_text(encoding='utf-8'))
definitions=[node for node in module.body if isinstance(node,ast.FunctionDef) and node.name in ['clamp','project','percentile']]
namespace={'math':math,'LENGTH':480+130*math.pi}
exec(compile(ast.Module(body=definitions,type_ignores=[]),'<geometry>','exec'),namespace)
project=namespace['project'];percentile=namespace['percentile']
metrics=[]
for path in raw.glob('*/*.csv'):
    label=path.parent.name;gain=float(label.split('-')[0][1:]);slow=float(label.split('-')[1][1:])
    rows=list(csv.DictReader(path.open(encoding='utf-8')))
    centre=[];sensor=[];corner=[];path_length=0;previous=(0,0)
    for r in rows:
        x,y=float(r['pose_x_mm']),float(r['pose_y_mm']);t=int(r['simulation_time_ms'])
        path_length+=math.hypot(x-previous[0],y-previous[1]);previous=(x,y)
        if t<1000:continue
        err=project(x,y)[0];centre.append(err)
        sx,sy,st=map(float,[r['sensor_pose_x_mm'],r['sensor_pose_y_mm'],r['sensor_pose_theta_rad']])
        se=project(sx+45*math.cos(st),sy+45*math.sin(st))[0]
        if int(r['controller_mode'])==1:sensor.append(se)
        if -30<=x<=90 and -130<=y<=-40:corner.append(err)
    metrics.append({'gain':gain,'slowdown':slow,'mean_path_speed_mm_s':path_length/30,
        'body_p95_mm':percentile(centre,.95),'bottom_left_body_p95_mm':percentile(corner,.95),
        'dn3_following_p95_mm':percentile(sensor,.95),
        'searching_s':sum(int(r['controller_mode'])==2 for r in rows)*.01,
        'stopped_s':sum(int(r['controller_mode'])==3 for r in rows)*.01,'raw_directory':label})
out=ROOT/'corner-check';out.mkdir(exist_ok=True)
with (out/'controller-sweep.csv').open('w',encoding='utf-8',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=list(metrics[0]));writer.writeheader();writer.writerows(metrics)
baseline=next(r for r in metrics if r['gain']==.01 and r['slowdown']==0)
baseline_csv=raw/baseline['raw_directory']/'sensor3-pwm45-seed11901.csv'
if baseline_csv.read_bytes()!=(ROOT/'evidence/sensor-ui-30s.csv').read_bytes():
    raise ValueError('Unchanged-controller corner run did not reproduce the GUI')
eligible=[r for r in metrics if r['mean_path_speed_mm_s']>=.9*baseline['mean_path_speed_mm_s']
    and r['body_p95_mm']<=baseline['body_p95_mm'] and r['stopped_s']==0]
best=min(eligible,key=lambda r:r['bottom_left_body_p95_mm']) if eligible else baseline
(out/'controller-sweep-summary.json').write_text(json.dumps({'baseline':baseline,'best_training_seed':best,
    'selection':'Reduce lower-left body p95 without increasing overall body p95 or losing >10% path speed; no stopped steps.',
    'scope':'One simulated seed at PWM45; not physical validation and not used to recalibrate sensors.'},indent=2)+'\n',encoding='utf-8')
shutil.copy2(raw/best['raw_directory']/'sensor3-pwm45-seed11901.csv',out/'candidate-control-30s.csv')
print(json.dumps({'baseline':baseline,'candidate':best},indent=2))
