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

  // Commands:
  //   W / B                 white / black reference batch
  //   T<n>                  set footprint trial_num
  //   F,<w>,<dir>,<pos>     footprint batch (10-column rows)
  static String command_line = "";
  while (Serial.available()) {
    const char character = static_cast<char>(Serial.read());
    if (character == '\n') {
      command_line.trim();
      if (command_line == "C") {
        continuousMode = !continuousMode;
        Serial.printf("# CONTINUOUS %s\n", continuousMode ? "ON" : "OFF");
      } else if (command_line == "W" || command_line == "B") {
        if (!captureActive) {
          captureMode = command_line == "W" ? CAPTURE_WHITE_REF : CAPTURE_BLACK_REF;
          Serial.printf("# ARMED %s reference: press the StampC3 user button once.\n",
                        captureMode == CAPTURE_WHITE_REF ? "white" : "black");
        }
      } else if (command_line.startsWith("T")) {
        const int trial = command_line.substring(1).toInt();
        if (trial > 0) {
          footprintTrial = static_cast<unsigned>(trial);
          Serial.printf("# trial_num set to %u.\n", footprintTrial);
        }
      } else if (command_line.startsWith("F,")) {
        const int first = command_line.indexOf(',');
        const int second = command_line.indexOf(',', first + 1);
        const int third = command_line.indexOf(',', second + 1);
        if (first >= 0 && second > first && third > second) {
          const int width = command_line.substring(first + 1, second).toInt();
          String direction = command_line.substring(second + 1, third);
          direction.trim();
          const float position = command_line.substring(third + 1).toFloat();
          if (width > 0 && (direction == "increasing" || direction == "decreasing")) {
            if (!captureActive) {
              footprintWidthMm = width;
              footprintDirection = direction;
              footprintPositionMm = position;
              captureMode = CAPTURE_FOOTPRINT;
              Serial.printf(
                "# ARMED footprint width=%d direction=%s position=%.1f trial=%u: press the button once.\n",
                width, footprintDirection.c_str(), position, footprintTrial);
            }
          } else {
            Serial.println("# ERROR: expected F,<width>,increasing|decreasing,<position_mm>.");
          }
        }
      }
      command_line = "";
    } else if (character != '\r' && command_line.length() < 64) {
      command_line += character;
    }
  }
  if (continuousMode) {
    if (robot.getSurfaceSensors()) {
      const RobotSurface_t &surface = robot.surface;
      Serial.printf("%lu,%u,%u,%u,%u,%u\n",
                    static_cast<unsigned long>(surface.timestamp_us),
                    static_cast<unsigned>(surface.reading[0]),
                    static_cast<unsigned>(surface.reading[1]),
                    static_cast<unsigned>(surface.reading[2]),
                    static_cast<unsigned>(surface.reading[3]),
                    static_cast<unsigned>(surface.reading[4]));
    }
    return;
  }

  if (captureMode != CAPTURE_NONE && !captureActive && robot.isButtonPressed()) {
    if (!robot.setMotorPWM(0, 0)) {
      Serial.println("# ERROR: robot did not acknowledge stop. Check power and retry.");
      captureMode = CAPTURE_NONE;
      return;
    }
    captureStartMs = now;
    captureSampleCount = 0;
    captureActive = true;
  }
  if (captureActive) runCapture(robot, now);
}

void Controller_c::runCapture(Robot_c &robot, unsigned long now) {
  const unsigned long elapsed = now - captureStartMs;
  if (elapsed < 1000) return; // Let the robot settle after the button press.
  if (elapsed >= 6000) {
    Serial.println("# TIMEOUT: fewer than 50 fresh snapshots. Rearm and repeat.");
    captureActive = false;
    captureMode = CAPTURE_NONE;
    return;
  }
  if (!robot.getSurfaceSensors()) return;
  const RobotSurface_t &surface = robot.surface;
  if (captureSampleCount && surface.timestamp_us == captureBatch[captureSampleCount - 1].timestamp_us) return;
  captureBatch[captureSampleCount++] = surface;
  if (captureSampleCount < CAPTURE_SAMPLES) return;

  const CaptureMode mode = captureMode;
  const unsigned trial = footprintTrial;
  const int width = footprintWidthMm;
  const float position = footprintPositionMm;
  const String direction = footprintDirection;

  // Write after sampling so 250 CSV lines do not alter acquisition timing.
  for (unsigned sample = 0; sample < CAPTURE_SAMPLES; ++sample) {
    const auto &snapshot = captureBatch[sample];
    for (unsigned sensor = 0; sensor < 5; ++sensor) {
      if (mode == CAPTURE_WHITE_REF) {
        Serial.printf("footprintWhiteReference,255,%u,%u,%lu,%u,%u\n", trial,
                      sample + 1, static_cast<unsigned long>(snapshot.timestamp_us),
                      sensor, static_cast<unsigned>(snapshot.reading[sensor]));
      } else if (mode == CAPTURE_BLACK_REF) {
        Serial.printf("footprintBlackReference,0,%u,%u,%lu,%u,%u\n", trial,
                      sample + 1, static_cast<unsigned long>(snapshot.timestamp_us),
                      sensor, static_cast<unsigned>(snapshot.reading[sensor]));
      } else {
        Serial.printf("footprintTest,0,%u,%u,%lu,%u,%u,%d,%s,%.1f\n", trial,
                      sample + 1, static_cast<unsigned long>(snapshot.timestamp_us),
                      sensor, static_cast<unsigned>(snapshot.reading[sensor]),
                      width, direction.c_str(), position);
      }
    }
  }
  if (mode == CAPTURE_FOOTPRINT) {
    Serial.printf("# DONE trial %u width=%d direction=%s position=%.1f.\n",
                  trial, width, direction.c_str(), position);
  } else {
    Serial.printf("# DONE %s reference trial %u.\n",
                  mode == CAPTURE_WHITE_REF ? "white" : "black", trial);
  }
  captureActive = false;
  captureMode = CAPTURE_NONE;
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
