#include "Controller.h"

const unsigned long Controller_c::UPDATE_INTERVAL_MS;
const unsigned long Controller_c::TELEMETRY_INTERVAL_MS;
const unsigned long Controller_c::RECOVERY_TIMEOUT_MS;
const uint16_t Controller_c::LINE_THRESHOLD;
constexpr float Controller_c::BASE_PWM;
constexpr float Controller_c::LINE_FOLLOW_GAIN;
constexpr float Controller_c::RECOVERY_LEFT_PWM;
constexpr float Controller_c::RECOVERY_RIGHT_PWM;

Controller_c::Controller_c()
  : update_timer(UPDATE_INTERVAL_MS),
    telemetry_timer(TELEMETRY_INTERVAL_MS) {
  reset();
}

void Controller_c::reset() {
  signal = 0;
  mode = WAITING;
  recovery_start_ms = 0;

}

uint8_t Controller_c::getSignal() const {
  return signal;
}

void Controller_c::setSignal(uint8_t requested_signal) {
  if (requested_signal == 0) {
    reset();
    return;
  }

  if (signal == 0) {
    signal = 1;
    mode = FOLLOWING_LINE;
    recovery_start_ms = 0;
  }
}

void Controller_c::update(Robot_c &robot, RobotWifiAP_c &server) {

  // Get the current count of milliseconds since the StampC3 was powered on.
  unsigned long now = robot.getMillis();

  // Check if our TaskTimer_c for the general controller update indicates
  // that it is the correct time to operate.  Note, we give the TaskTimer_c
  // the current count in milliseconds.
  // We do this because we don't want to query the robot faster than at 10ms
  // intervals.
  if (!update_timer.isReady(now)) {

    // TaskTimer_c says it is not ready, so we simply end this call to
    // the controller here by calling return.
    return;
  }

  // The TaskTimer_c was ready, so we now reset the TaskTimer_c so it
  // begins counting again.  We now run the remaining controller code.
  update_timer.resetTimer(now);

  // Read "S<0..255>" from USB serial to label the next saturation batch.
  static String command_line = "";
  while (Serial.available()) {
    const char character = static_cast<char>(Serial.read());
    if (character == '\n') {
      command_line.trim();
      if (command_line.startsWith("S")) {
        const int value = command_line.substring(1).toInt();
        if (value >= 0 && value <= 255) {
          if (!saturationCapturing) {
            saturationValue = value;
            Serial.printf("# ARMED trial=%u surface_value=%d: press the StampC3 user button once.\n",
                          saturationTrial, value);
          }
        } else {
          Serial.println("# ERROR: surface value must be 0..255.");
        }
      } else if (command_line.startsWith("T")) {
        const int trial = command_line.substring(1).toInt();
        if (trial > 0) {
          saturationTrial = static_cast<unsigned>(trial);
          Serial.printf("# trial_num set to %u.\n", saturationTrial);
        }
      }
      command_line = "";
    } else if (character != '\r' && command_line.length() < 16) {
      command_line += character;
    }
  }
  if (saturationValue >= 0 && !saturationCapturing && robot.isButtonPressed()) {
    if (!robot.setMotorPWM(0, 0)) {
      Serial.println("# ERROR: robot did not acknowledge stop. Check power and retry.");
      saturationValue = -1;
      return;
    }
    saturationStartMs = now;
    saturationSampleCount = 0;
    saturationCapturing = true;
  }
  if (saturationCapturing) testSaturation(robot, now);
}

void Controller_c::testSaturation(Robot_c &robot, unsigned long now) {
  const unsigned long elapsed = now - saturationStartMs;
  if (elapsed < 1000) return; // Let the robot settle after the button press.
  if (elapsed >= 6000) {
    Serial.println("# TIMEOUT: fewer than 50 fresh snapshots. Rearm and repeat.");
    saturationCapturing = false;
    saturationValue = -1;
    return;
  }
  if (!robot.getSurfaceSensors()) return;
  const RobotSurface_t &surface = robot.surface;
  if (saturationSampleCount && surface.timestamp_us == saturationBatch[saturationSampleCount - 1].timestamp_us) return;
  saturationBatch[saturationSampleCount++] = surface;
  if (saturationSampleCount < SATURATION_SAMPLES) return;

  const int value = saturationValue;
  const unsigned trial = saturationTrial;
  // Write after sampling so 350 CSV lines do not alter acquisition timing.
  for (unsigned sample = 0; sample < SATURATION_SAMPLES; ++sample) {
    const auto &snapshot = saturationBatch[sample];
    for (unsigned sensor = 0; sensor < 5; ++sensor) {
      Serial.printf("saturationTest,%d,%u,%u,%lu,%u,%u\n", value, trial,
                    sample + 1, static_cast<unsigned long>(snapshot.timestamp_us),
                    sensor, static_cast<unsigned>(snapshot.reading[sensor]));
    }
  }
  Serial.printf("# DONE trial %u: 50 snapshots at surface_value=%d. Reposition and rearm.\n",
                trial, value);
  saturationCapturing = false;
  saturationValue = -1;
}

void Controller_c::sensorTest(Robot_c &robot) {
  robot.setMotorPWM(0, 0);
  const auto &sensor = robot.surface.reading;
  Serial.printf("%u,%u,%u,%u,%u\n", static_cast<unsigned>(sensor[0]),
                static_cast<unsigned>(sensor[1]), static_cast<unsigned>(sensor[2]),
                static_cast<unsigned>(sensor[3]), static_cast<unsigned>(sensor[4]));
}

bool Controller_c::lineDetected(const Robot_c &robot) const {
  // Note: only using the central sensor to detect a line.
  if (robot.surface.reading[2] >= LINE_THRESHOLD) {
    return true;
  }

  return false;
}

void Controller_c::runLineFollower(Robot_c &robot, unsigned long now) {
  bool line_detected = lineDetected(robot);

  if (!line_detected && mode == FOLLOWING_LINE) {
    mode = SEARCHING_FOR_LINE;
    recovery_start_ms = now;
  }

  if (mode == SEARCHING_FOR_LINE) {
    if (line_detected) {
      mode = FOLLOWING_LINE;
    } else if (now - recovery_start_ms >= RECOVERY_TIMEOUT_MS) {
      mode = STOPPED;
    }
  }

  if (mode == STOPPED) {
    robot.setMotorPWM(0, 0);
    return;
  }

  if (mode == SEARCHING_FOR_LINE) {
    robot.setMotorPWM(RECOVERY_LEFT_PWM, RECOVERY_RIGHT_PWM);
    return;
  }

  float error = (float)robot.surface.reading[1] - (float)robot.surface.reading[3];
  float turn = error * LINE_FOLLOW_GAIN;
  robot.setMotorPWM(BASE_PWM - turn, BASE_PWM + turn);
}

void Controller_c::publishTelemetry(Robot_c &robot, RobotWifiAP_c &server, unsigned long timestamp_ms) {
  server.printf(
    "%lu,%.2f,%.2f,%.5f,%d,%d,%ld,%ld,%u,%u,%u,%u,%u,%u\n",
    timestamp_ms,
    odometry.pose.x,
    odometry.pose.y,
    odometry.pose.theta,
    robot.getLeftMotorPWM(),
    robot.getRightMotorPWM(),
    (long)robot.getLeftEncoderCount(),
    (long)robot.getRightEncoderCount(),
    robot.surface.reading[0],
    robot.surface.reading[1],
    robot.surface.reading[2],
    robot.surface.reading[3],
    robot.surface.reading[4],
    signal
  );
  if ( Serial ) { // If serial is connected
    Serial.printf(
      "%lu,%.2f,%.2f,%.5f,%d,%d,%ld,%ld,%u,%u,%u,%u,%u,%u\n",
      timestamp_ms,
      odometry.pose.x,
      odometry.pose.y,
      odometry.pose.theta,
      robot.getLeftMotorPWM(),
      robot.getRightMotorPWM(),
      (long)robot.getLeftEncoderCount(),
      (long)robot.getRightEncoderCount(),
      robot.surface.reading[0],
      robot.surface.reading[1],
      robot.surface.reading[2],
      robot.surface.reading[3],
      robot.surface.reading[4],
      signal
    );
  }
}
