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

  // Ask the robot for latest information on surface reflectance sensors.
  robot.getSurfaceSensors();

  // Ask the robot for the latest encoder information, and then use this
  // to update the odometry on board the StampC3 (see OdometryModel.h).
  if (robot.getEncoders()) {
    odometry.update(robot.getLeftEncoderCount(), robot.getRightEncoderCount());
  }

  // Pose estimation from the Pololu 3Pi robot itself.
  robot.getPose();

  // While waiting, a button press sets signal to 1 and starts the physical
  // robot's line follower, even without Processing connected. The transmitted
  // signal also starts an armed Digital Twin live comparison. This is a start
  // control, not a start/stop toggle; further presses are ignored while signal is 1.
  if (signal == 0) {
    if (robot.isButtonPressed()) {
      setSignal(1);
    }
  }

  // The user has started the demonstration, so we run the line following
  // controller code.
  if (signal == 1) {
    // runLineFollower(robot, now);
    // reportOdometry(robot, now);
    // runTranslationTrial(robot, now);
    runRotationTrial(robot, now);

  }

  // Use another TaskTimer_c to limit how often we transmit telemetry data
  // on WiFi and Serial.
  if (telemetry_timer.isReady(now)) {
    telemetry_timer.resetTimer(now);
    // publishTelemetry(robot, server, now);

  }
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

// Own code: remember whether the CSV header has been printed
static bool header_printed = false;

void Controller_c::reportOdometry(Robot_c &robot, unsigned long now) {
  // Print the CSV header once when logging starts
  if (!header_printed) {
    Serial.println("sample_time_ms,left_encoder_count,right_encoder_count,odometry_x_mm,odometry_y_mm,odometry_theta_rad");
    header_printed = true;
  }
  // Print one row: time, encoder counts and local pose
  Serial.printf("%lu,%ld,%ld,%.2f,%.2f,%.4f\n",
                now,
                (long)robot.getLeftEncoderCount(),
                (long)robot.getRightEncoderCount(),
                odometry.pose.x,
                odometry.pose.y,
                odometry.pose.theta);
}

// Own code: settings for the translation trials (exercise 02)
static const char *TRIAL_TEST_NAME = "translation";
static const float COMMANDED_DISTANCE_MM = 100.0f;
static const unsigned long PRE_ROLL_MS = 1000;
static const unsigned long POST_ROLL_MS = 1000;
static const unsigned long HELPER_START_TIMEOUT_MS = 500;

// Own code: trial state kept between control cycles
enum TrialPhase { PHASE_IDLE, PHASE_PRE_ROLL, PHASE_MOVING, PHASE_POST_ROLL };
static TrialPhase trial_phase = PHASE_IDLE;
static unsigned long phase_start_ms = 0;
static unsigned long trial_num = 0;
static bool helper_seen_running = false;
static uint8_t helper_final_state = MOTION_STATUS_IDLE;

void Controller_c::runTranslationTrial(Robot_c &robot, unsigned long now) {
  // Start a new trial on the first cycle after the button press
  if (trial_phase == PHASE_IDLE) {
    trial_num = trial_num + 1;
    odometry.reset(0.0f, 0.0f, 0.0f);
    helper_seen_running = false;
    helper_final_state = MOTION_STATUS_IDLE;
    trial_phase = PHASE_PRE_ROLL;
    phase_start_ms = now;
    Serial.println("test_name,trial_num,commanded_distance_mm,sample_time_ms,left_encoder_count,right_encoder_count,odometry_x_mm,odometry_y_mm,odometry_theta_rad");
  }

  // Stay still during the pre-roll, then start the motion helper once
  if (trial_phase == PHASE_PRE_ROLL && now - phase_start_ms >= PRE_ROLL_MS) {
    if (robot.startMoveDistance(COMMANDED_DISTANCE_MM)) {
      trial_phase = PHASE_MOVING;
    } else {
      helper_final_state = 0xFF;
      trial_phase = PHASE_POST_ROLL;
    }
    phase_start_ms = now;
  }

  // Poll the helper until it has been seen running and has then stopped
  if (trial_phase == PHASE_MOVING && robot.getMotionStatus()) {
    if (robot.motion_status.state == MOTION_STATUS_RUNNING) {
      helper_seen_running = true;
    }
    bool finished = helper_seen_running && robot.motion_status.state != MOTION_STATUS_RUNNING;
    bool never_started = !helper_seen_running && now - phase_start_ms >= HELPER_START_TIMEOUT_MS;
    if (finished || never_started) {
      helper_final_state = never_started ? 0xFE : robot.motion_status.state;
      trial_phase = PHASE_POST_ROLL;
      phase_start_ms = now;
    }
  }

  // Print one row: labels, time, encoder counts and local pose
  Serial.printf("%s,%lu,%.1f,%lu,%ld,%ld,%.2f,%.2f,%.4f\n",
                TRIAL_TEST_NAME,
                trial_num,
                COMMANDED_DISTANCE_MM,
                now,
                (long)robot.getLeftEncoderCount(),
                (long)robot.getRightEncoderCount(),
                odometry.pose.x,
                odometry.pose.y,
                odometry.pose.theta);

  // End the trial after the post-roll and wait for the next button press
  if (trial_phase == PHASE_POST_ROLL && now - phase_start_ms >= POST_ROLL_MS) {
    Serial.printf("# trial_end,%lu,%u,%.3f,%.3f,%.3f\n",
                  trial_num,
                  helper_final_state,
                  odometry.leftWheelRadiusMm,
                  odometry.rightWheelRadiusMm,
                  odometry.wheelSeparationMm);
    trial_phase = PHASE_IDLE;
    setSignal(0);
  }
}

// Own code: settings for the rotation trials (exercise 03)
static const char *ROTATION_TEST_NAME = "rotation";
static const float R_EFF_MM = 16.21f;
static float commanded_angle_rad = PI;

// Own code: read a commanded angle such as "angle_deg=180" sent by the capture script
static void readAngleCommand() {
  while (Serial.available() > 0) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.startsWith("angle_deg=")) {
      commanded_angle_rad = line.substring(10).toFloat() * PI / 180.0f;
    }
  }
}

void Controller_c::runRotationTrial(Robot_c &robot, unsigned long now) {
  // Start a new trial: read the command, apply the calibrated radius and reset odometry
  if (trial_phase == PHASE_IDLE) {
    readAngleCommand();
    odometry.setLeftWheelRadiusMm(R_EFF_MM);
    odometry.setRightWheelRadiusMm(R_EFF_MM);
    trial_num = trial_num + 1;
    odometry.reset(0.0f, 0.0f, 0.0f);
    helper_seen_running = false;
    helper_final_state = MOTION_STATUS_IDLE;
    trial_phase = PHASE_PRE_ROLL;
    phase_start_ms = now;
    Serial.println("test_name,trial_num,commanded_angle_rad,sample_time_ms,left_encoder_count,right_encoder_count,odometry_x_mm,odometry_y_mm,odometry_theta_rad");
  }

  // Stay still during the pre-roll, then start the rotation helper once
  if (trial_phase == PHASE_PRE_ROLL && now - phase_start_ms >= PRE_ROLL_MS) {
    if (robot.startRotateAngle(commanded_angle_rad)) {
      trial_phase = PHASE_MOVING;
    } else {
      helper_final_state = 0xFF;
      trial_phase = PHASE_POST_ROLL;
    }
    phase_start_ms = now;
  }

  // Poll the helper until it has been seen running and has then stopped
  if (trial_phase == PHASE_MOVING && robot.getMotionStatus()) {
    if (robot.motion_status.state == MOTION_STATUS_RUNNING) {
      helper_seen_running = true;
    }
    bool finished = helper_seen_running && robot.motion_status.state != MOTION_STATUS_RUNNING;
    bool never_started = !helper_seen_running && now - phase_start_ms >= HELPER_START_TIMEOUT_MS;
    if (finished || never_started) {
      helper_final_state = never_started ? 0xFE : robot.motion_status.state;
      trial_phase = PHASE_POST_ROLL;
      phase_start_ms = now;
    }
  }

  // Print one row: labels, time, encoder counts and local pose
  Serial.printf("%s,%lu,%.4f,%lu,%ld,%ld,%.2f,%.2f,%.4f\n",
                ROTATION_TEST_NAME,
                trial_num,
                commanded_angle_rad,
                now,
                (long)robot.getLeftEncoderCount(),
                (long)robot.getRightEncoderCount(),
                odometry.pose.x,
                odometry.pose.y,
                odometry.pose.theta);

  // End the trial after the post-roll and wait for the next button press
  if (trial_phase == PHASE_POST_ROLL && now - phase_start_ms >= POST_ROLL_MS) {
    Serial.printf("# trial_end,%lu,%u,%.3f,%.3f,%.3f\n",
                  trial_num,
                  helper_final_state,
                  odometry.leftWheelRadiusMm,
                  odometry.rightWheelRadiusMm,
                  odometry.wheelSeparationMm);
    trial_phase = PHASE_IDLE;
    setSignal(0);
  }
}
