"""Run the actual Processing model in a headless fixed-step experiment.

Build uses Processing's Java preprocessor; execution uses its PImage/PGraphics
and the copied team robot, controller, motor and odometry classes. No UI or WiFi
is involved. The copied test controller makes BASE_PWM writable for the sweep.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--processing-home',type=Path,default=Path('C:/Program Files/Processing'))
parser.add_argument('--work',type=Path,required=True)
parser.add_argument('--output',type=Path,default=ROOT/'replay-results')
parser.add_argument('--reference-source',type=Path,help='Optional unmodified team DigitalTwin directory for exact control checks')
args=parser.parse_args()
args.work=args.work.resolve();args.output=args.output.resolve()
if args.work.exists() or args.output.exists():
    raise SystemExit('Choose fresh work/output directories; existing runs are never overwritten.')
args.work.mkdir(parents=True);args.output.mkdir(parents=True)
processing=args.processing_home.resolve()
java=processing/'app/resources/jdk/bin/java.exe'
resource=processing/'app/resources'
classpath=str(processing/'app/*')
files=['Controller.pde','RobotSimulation.pde','OdometryModel.pde','OdometryCalibration.pde',
       'MotorsModel.pde','TaskTimer.pde','SurfaceSensorModel.pde','SurfaceSensorCalibration.pde']

def run(source,folder,label,reference):
    sketch=folder/'SensorABHarness';sketch.mkdir(parents=True)
    raw=args.output/label;raw.mkdir()
    for name in files:
        actual=source/name
        if name=='SurfaceSensorCalibration.pde' and reference:
            actual=ROOT/'DigitalTwin'/name
        shutil.copy2(actual,sketch/name)
    controller=sketch/'Controller.pde'
    text=controller.read_text(encoding='utf-8')
    anchor='final float BASE_PWM = 45;'
    if text.count(anchor)!=1:
        raise RuntimeError('Unexpected team controller; inspect before changing sweep input')
    controller.write_text(text.replace(anchor,'float BASE_PWM = 45;'),encoding='utf-8')
    harness=(ROOT/'tools/SensorABHarness.pde').read_text(encoding='utf-8')
    if reference:
        # Reference sensors intentionally have no new model fields.
        start=harness.index('void sensorChecks() {')
        end=harness.index('void runSuite(',start)
        harness=harness[:start]+'void sensorChecks() { }\n\n'+harness[end:]
    (sketch/'SensorABHarness.pde').write_text(harness,encoding='utf-8')
    build=folder/'build'
    command=[str(java),f'-Dcompose.application.resources.dir={resource}','-cp',classpath,
             'processing.mode.java.Commander',f'--sketch={sketch}',f'--output={build}','--build']
    logs=[]
    for command in [command,[str(java),'-Djava.awt.headless=true','-cp',str(build)+os.pathsep+classpath,
                            'SensorABHarness',str(source/'data/surface.png'),str(raw),str(reference).lower()]]:
        completed=subprocess.run(command,text=True,encoding='utf-8',errors='replace',capture_output=True,timeout=120)
        logs.append(completed.stdout+completed.stderr)
        if completed.returncode:
            (args.output/f'{label}-execution.log').write_text('\n'.join(logs),encoding='utf-8')
            raise RuntimeError(f'{label} failed; inspect the execution log')
    (args.output/f'{label}-execution.log').write_text('\n'.join(logs),encoding='utf-8')
    print('\n'.join(logs))
    return raw

integrated=run(ROOT/'DigitalTwin',args.work/'integrated','integrated',False)
checks={}
if args.reference_source:
    reference=run(args.reference_source.resolve(),args.work/'reference','reference',True)
    for base in [45,55,65]:
        name=f'sensor0-pwm{base}-seed11901.csv'
        same=(integrated/name).read_bytes()==(reference/name).read_bytes()
        checks[name]=same
        if not same:raise RuntimeError('Ideal-mode regression differs from original: '+name)
manifest={'processing_home':str(processing),'duration_simulation_ms':30000,'step_ms':10,
          'base_pwm_values':[45,55,65],'sensor_modes':[0,1,2,3],
          'noise_seeds':[11901,11902,11903,11904,11905],
          'motor_and_odometry':'unchanged team defaults from provided archive',
          'original_ideal_regression':checks,
          'input_map_sha256':hashlib.sha256((ROOT/'DigitalTwin/data/surface.png').read_bytes()).hexdigest(),
          'model_files_sha256':{name:hashlib.sha256((ROOT/'DigitalTwin'/name).read_bytes()).hexdigest() for name in files}}
(args.output/'experiment-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('Recorded 36 integrated runs; control-equivalence checks:',checks)
