/**
 * @brief Paired motor-response model for the simulated robot.
 * @details Four selectable branches support a controlled A/B comparison
 * against the course baseline:
 *
 *   MODEL_BASELINE             original ideal linear map (course baseline)
 *   MODEL_DEADBAND             baseline map plus the measured start thresholds
 *   MODEL_MEASURED_STATIC      measured loaded steady-state map + start thresholds
 *   MODEL_MEASURED_HYSTERESIS  measured map + start/continue thresholds
 *
 * Set MODEL_MODE below to select the branch. The measured values come from
 * Group 119's motor work: exercise 4-G (loaded steady sweep, desk surface,
 * 2026-11-01), exercise 3-G (loaded start thresholds, 2026-11-01) and the
 * continued-motion test (desk, single wheel, 2026-11-10).
 * The map is steady-state only; the measured transient (slew limit S and time
 * constant tau) is a separate candidate and is not represented here.
 */
static class MotorsModel_c {
  /** @brief Original course baseline: PWM -200..200 -> -0.25..0.25 mm/ms. */
  final float maximumWheelSpeedMmPerMs = 0.25;

  /** @brief Model branches; see the class comment. */
  static final int MODEL_BASELINE = 0;
  static final int MODEL_DEADBAND = 1;
  static final int MODEL_MEASURED_STATIC = 2;
  static final int MODEL_MEASURED_HYSTERESIS = 3;

  /** @brief Experiment switch. Use MODEL_BASELINE to reproduce the course twin. */
  static final int MODEL_MODE = MODEL_MEASURED_HYSTERESIS;

  MotorModel_c left = new MotorModel_c(0);
  MotorModel_c right = new MotorModel_c(1);

  /** @brief Stores requested left and right PWM values after limiting them. */
  void setPWM(float leftPwm, float rightPwm) {
    left.setPWM(leftPwm);
    right.setPWM(rightPwm);
  }

  /** @brief Updates both wheel-speed estimates for the current PWM. */
  void update() {
    left.update(maximumWheelSpeedMmPerMs);
    right.update(maximumWheelSpeedMmPerMs);
  }

  /** @return Human-readable name of the selected model branch. */
  static String modelName() {
    if (MODEL_MODE == MODEL_BASELINE) return "baseline";
    if (MODEL_MODE == MODEL_DEADBAND) return "deadband";
    if (MODEL_MODE == MODEL_MEASURED_HYSTERESIS) return "measured_hysteresis";
    return "measured_static";
  }
}

/**
 * @brief One motor: baseline linear map, deadband, measured static map, or
 * measured map with start/continue hysteresis.
 * @details Reverse rows are fitted on |PWM|, so the measured table stores
 * negative speeds for reverse. One encoder count is
 * OdometryCalibration_c.MM_PER_COUNT: 0.284260 mm with the calibrated
 * 16.21 mm wheel radius, 0.280578 mm with the course default 16.0 mm
 * (358.3 counts/rev; see docs/odometry-model.md).
 */
static class MotorModel_c {
  int wheel;                 // 0 = left, 1 = right
  float pwm = 0;
  float speedMmPerMs = 0;

  static final float MM_PER_COUNT = OdometryCalibration_c.MM_PER_COUNT;

  // Start thresholds from exercise 3-G (loaded, sustained motion, n = 5).
  // [wheel][0 = forward, 1 = reverse]. At exactly the threshold the wheel
  // starts; below it the model commands zero speed.
  static final float[][] DEADBAND_PWM = {
    {45.0, 35.0},            // left
    {45.0, 45.0}             // right
  };

  // Continued-motion thresholds from the 2026-11-10 test: a wheel already
  // rolling keeps moving below its starts-from-rest threshold. Right/forward
  // needs 30 for 5/5; at 25 it was only 3/5, so the deterministic model uses 30.
  static final float[][] CONTINUE_PWM = {
    {25.0, 25.0},            // left
    {30.0, 25.0}             // right
  };

  // Measured steady-state medians (counts/s). PWM 25-35 are the continued-
  // motion late-window speeds from 2026-11-10 (single wheel, desk); PWM 40-200
  // are the 4-G loaded sweep (opposite pair, desk). Breakpoints are |PWM|.
  static final float[] PWM_BREAKPOINTS = {
    25, 30, 35, 40, 50, 60, 70, 80, 90, 100,
    110, 120, 130, 140, 150, 160, 170, 180, 190, 200
  };
  static final float[][] SPEED_TABLE_CPS = {
    // left forward
    {161.7, 256.0, 319.4, 402.6, 556.4, 703.3, 847.1, 988.0, 1128.0,
     1268.7, 1409.0, 1548.0, 1687.0, 1824.0, 1961.0, 2099.9, 2236.0,
     2248.7, 2248.7, 2247.7},
    // left reverse
    {-149.7, -228.0, -311.4, -380.0, -527.5, -659.0, -806.0, -938.0,
     -1085.0, -1217.0, -1363.6, -1496.0, -1643.0, -1777.2, -1920.0,
     -2043.9, -2173.8, -2305.0, -2313.0, -2315.0},
    // right forward
    {165.7, 232.0, 333.3, 388.6, 541.5, 690.0, 839.2, 986.0, 1111.9,
     1257.0, 1400.0, 1540.0, 1663.4, 1802.2, 1939.1, 2061.0, 2070.9,
     2066.9, 2065.0, 2064.9},
    // right reverse
    {-143.7, -240.0, -315.4, -396.5, -534.5, -682.3, -830.2, -964.0,
     -1110.9, -1257.0, -1390.6, -1539.0, -1672.0, -1822.0, -1954.1,
     -2095.9, -2140.0, -2137.0, -2136.8, -2137.9}
  };

  MotorModel_c(int wheelIndex) {
    wheel = wheelIndex;
  }

  /** @brief Limits and stores a requested PWM value in [-200, +200]. */
  void setPWM(float value) {
    pwm = constrain(value, -200, 200);
  }

  /** @brief Updates the wheel-speed estimate for the current PWM.
   * @param maximumSpeed Baseline map limit in mm/ms (used by modes 0 and 1).
   */
  void update(float maximumSpeed) {
    if (MotorsModel_c.MODEL_MODE == MotorsModel_c.MODEL_BASELINE) {
      speedMmPerMs = map(pwm, -200, 200, -maximumSpeed, maximumSpeed);
      return;
    }

    int direction = pwm >= 0 ? 0 : 1;
    float magnitude = abs(pwm);

    // Hysteresis: a stationary wheel needs the starts-from-rest threshold,
    // while a wheel already rolling only needs the lower continued threshold.
    // This is what prevents the model from stopping a wheel that the real
    // robot would keep rolling at 25-30 PWM.
    boolean rolling = abs(speedMmPerMs) > 0.001;
    float threshold = DEADBAND_PWM[wheel][direction];
    if (MotorsModel_c.MODEL_MODE == MotorsModel_c.MODEL_MEASURED_HYSTERESIS
        && rolling) {
      threshold = CONTINUE_PWM[wheel][direction];
    }
    if (magnitude < threshold) {
      speedMmPerMs = 0;
      return;
    }

    if (MotorsModel_c.MODEL_MODE == MotorsModel_c.MODEL_DEADBAND) {
      speedMmPerMs = map(pwm, -200, 200, -maximumSpeed, maximumSpeed);
      return;
    }

    float speedCps = interpolateCps(wheel * 2 + direction, magnitude);
    speedMmPerMs = speedCps * MM_PER_COUNT / 1000.0;
  }

  /** @brief Linear interpolation of the measured steady-state table.
   * @param row Table row: wheel * 2 + direction (0 = left forward,
   * 1 = left reverse, 2 = right forward, 3 = right reverse).
   * @param magnitude Absolute requested PWM.
   * @return Measured wheel speed in counts/s, signed by direction.
   */
  float interpolateCps(int row, float magnitude) {
    float[] table = SPEED_TABLE_CPS[row];
    int last = PWM_BREAKPOINTS.length - 1;
    if (magnitude <= PWM_BREAKPOINTS[0]) {
      return table[0];
    }
    if (magnitude >= PWM_BREAKPOINTS[last]) {
      return table[last];
    }

    int i = 0;
    while (i < last && magnitude > PWM_BREAKPOINTS[i + 1]) {
      i++;
    }
    float x0 = PWM_BREAKPOINTS[i];
    float x1 = PWM_BREAKPOINTS[i + 1];
    float t = (magnitude - x0) / (x1 - x0);
    return table[i] + t * (table[i + 1] - table[i]);
  }
}
