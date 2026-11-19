"""Create a fresh, observational GUI capture sketch from the integrated model.

Open the generated DigitalTwin.pde in Processing 4. Three rendered PNG frames
and a 30-second CSV are saved by Processing itself, without changing the model.
"""
from pathlib import Path
import argparse
import shutil
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path,help='Fresh sketch parent directory')
args=parser.parse_args()
destination=args.output.resolve()/'DigitalTwin'
if destination.exists():raise SystemExit('Choose a new capture directory; never overwrite a run.')
shutil.copytree(ROOT/'DigitalTwin',destination)
main=destination/'DigitalTwin.pde'
text=main.read_text(encoding='utf-8')
anchor='  simulator = new Simulator(this, SURFACE_OFFSET_X_MM, SURFACE_OFFSET_Y_MM);'
if text.count(anchor)!=1:raise ValueError('Unexpected simulator setup')
text=text.replace(anchor,anchor+'\n  beginSensorEvidence();')
anchor='  simulator.draw();'
if text.count(anchor)!=1:raise ValueError('Unexpected draw path')
text=text.replace(anchor,anchor+'\n  saveSensorEvidenceFrame();')
text=text.replace('  simulator.update();','  if (!sensorEvidenceDone) simulator.update();')
main.write_text(text,encoding='utf-8')
path=destination/'Simulator.pde'
text=path.read_text(encoding='utf-8')
anchor='      robot.updatePhysics(simulationUpdateIntervalMs);'
if text.count(anchor)!=1:raise ValueError('Unexpected fixed-step path')
text=text.replace(anchor,anchor+'\n      recordSensorEvidenceStep();\n      if (sensorEvidenceDone) return;')
path.write_text(text,encoding='utf-8')
logger='''/** Observational CSV and rendered-frame capture; no controller/model edits. */
PrintWriter sensorEvidenceCsv;
boolean sensorEvidenceDone=false;
int sensorEvidenceFrameIndex=0;
long[] sensorEvidenceFrameTargets={10000L,20000L,30000L};
float previousSensorX=0,previousSensorY=0,previousSensorTheta=-PI/2.0;

void beginSensorEvidence() {
  sensorEvidenceCsv=createWriter("sensor-ui-30s.csv");
  sensorEvidenceCsv.println("simulation_time_ms,pose_x_mm,pose_y_mm,pose_theta_rad,left_pwm,right_pwm,left_speed_mm_s,right_speed_mm_s,left_encoder_count,right_encoder_count,surface_0,surface_1,surface_2,surface_3,surface_4,controller_mode,start_signal,sensor_pose_x_mm,sensor_pose_y_mm,sensor_pose_theta_rad");
}

void recordSensorEvidenceStep() {
  if (sensorEvidenceDone) return;
  Robot_c r=simulator.robot;
  sensorEvidenceCsv.println(r.getMillis()+","+r.odometry.pose.x+","+r.odometry.pose.y+","+
    r.odometry.pose.theta+","+r.motors.left.pwm+","+r.motors.right.pwm+","+
    (r.motors.left.speedMmPerMs*1000)+","+(r.motors.right.speedMmPerMs*1000)+","+
    r.odometry.encoders.left+","+r.odometry.encoders.right+","+
    r.surface.reading[0]+","+r.surface.reading[1]+","+r.surface.reading[2]+","+
    r.surface.reading[3]+","+r.surface.reading[4]+","+simulator.controller.mode+","+
    simulator.controller.getSignal()+","+previousSensorX+","+previousSensorY+","+previousSensorTheta);
  previousSensorX=r.odometry.pose.x;previousSensorY=r.odometry.pose.y;previousSensorTheta=r.odometry.pose.theta;
  if (r.getMillis()>=30000) {
    sensorEvidenceCsv.flush();sensorEvidenceCsv.close();sensorEvidenceDone=true;
    surface.setTitle("Group 119 - Aliiiaowo hierarchical sensor - DONE 30s");
    println("SENSOR_EVIDENCE_DONE: "+sketchPath("sensor-ui-30s.csv"));
  }
}

void saveSensorEvidenceFrame() {
  if (sensorEvidenceFrameIndex<sensorEvidenceFrameTargets.length
      && simulator.robot.getMillis()>=sensorEvidenceFrameTargets[sensorEvidenceFrameIndex]) {
    saveFrame("evidence/sensor-at-"+simulator.robot.getMillis()+"ms.png");
    sensorEvidenceFrameIndex++;
  }
  // Keep repainting the frozen state so exposing the window cannot blank it.
  if (sensorEvidenceDone) frameRate(15);
}
'''
(destination/'SensorEvidence.pde').write_text(logger,encoding='utf-8')
identity={p.relative_to(ROOT/'DigitalTwin').as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
          for p in (ROOT/'DigitalTwin').rglob('*') if p.is_file()}
(destination/'source-hashes.json').write_text(json.dumps(identity,indent=2)+'\n',encoding='utf-8')
print(destination)
