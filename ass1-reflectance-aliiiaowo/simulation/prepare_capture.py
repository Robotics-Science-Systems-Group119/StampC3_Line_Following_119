"""Create an observational Processing sketch from an unchanged team DigitalTwin.

Usage: python prepare_capture.py /path/to/team/repository /path/to/output
The output must not already exist. Open CaptureBaseline.pde in Processing 4.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('repository', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
source = args.repository.resolve() / 'DigitalTwin'
destination = args.output.resolve() / 'CaptureBaseline'
if destination.exists():
    raise SystemExit('CaptureBaseline already exists; choose a fresh output directory.')
shutil.copytree(source, destination)
main = destination / 'DigitalTwin.pde'
text = main.read_text(encoding='utf-8')
anchor = '  simulator = new Simulator(this, SURFACE_OFFSET_X_MM, SURFACE_OFFSET_Y_MM);'
if text.count(anchor) != 1:
    raise SystemExit('Unexpected sketch setup; inspect source before applying capture hooks.')
text = text.replace(anchor, anchor + '\n  surface.setTitle("CW2026 Baseline Capture");\n  beginBaselineCapture();')
(destination / 'CaptureBaseline.pde').write_text(text, encoding='utf-8')
main.unlink()
(destination / 'sketch.properties').write_text('main=CaptureBaseline.pde\n', encoding='utf-8')
simulator = destination / 'Simulator.pde'
text = simulator.read_text(encoding='utf-8')
anchor = '      robot.updatePhysics(simulationUpdateIntervalMs);'
if text.count(anchor) != 1:
    raise SystemExit('Unexpected physics step; inspect source before applying capture hook.')
text = text.replace(anchor, anchor + '\n      recordBaselineStep();\n      if (baselineCaptureFinished) return;')
simulator.write_text(text, encoding='utf-8')
logger = '''/** Observational logger; leaves controller and physical models unchanged. */
PrintWriter baselineCsv;
boolean baselineCaptureFinished = false;
final long BASELINE_CAPTURE_DURATION_MS = 30000;

void beginBaselineCapture() {
  simulator.showTelemetry = true;
  baselineCsv = createWriter("baseline-30s.csv");
  baselineCsv.println("simulation_time_ms,pose_x_mm,pose_y_mm,pose_theta_rad,left_pwm,right_pwm,left_speed_mm_s,right_speed_mm_s,left_encoder_count,right_encoder_count,surface_0,surface_1,surface_2,surface_3,surface_4,controller_mode,start_signal");
}

void recordBaselineStep() {
  if (baselineCaptureFinished) return;
  Robot_c r = simulator.robot;
  baselineCsv.println(r.getMillis()+","+r.odometry.pose.x+","+r.odometry.pose.y+","+r.odometry.pose.theta+","+
    r.motors.left.pwm+","+r.motors.right.pwm+","+
    (r.motors.left.speedMmPerMs*1000.0)+","+(r.motors.right.speedMmPerMs*1000.0)+","+
    r.odometry.encoders.left+","+r.odometry.encoders.right+","+
    r.surface.reading[0]+","+r.surface.reading[1]+","+r.surface.reading[2]+","+
    r.surface.reading[3]+","+r.surface.reading[4]+","+
    simulator.controller.mode+","+simulator.controller.getSignal());
  if (r.getMillis() >= BASELINE_CAPTURE_DURATION_MS) {
    baselineCsv.flush();
    baselineCsv.close();
    baselineCaptureFinished = true;
    surface.setTitle("CW2026 Baseline Capture - DONE 30s");
    println("BASELINE_CAPTURE_DONE: "+sketchPath("baseline-30s.csv"));
    noLoop();
  }
}
'''
(destination / 'BaselineCapture.pde').write_text(logger, encoding='utf-8')
identity = {str(p.relative_to(source)).replace('\\','/'): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(source.rglob('*')) if p.is_file()}
(destination / 'source-hashes.json').write_text(json.dumps(identity, indent=2)+'\n', encoding='utf-8')
print(destination)
