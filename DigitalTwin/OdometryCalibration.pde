// Odometry geometry shared by the simulator and the motor model.
// 2026-11-16 version: ass1-odometry-czh (ZiHeng's car: r = 16.21 mm, B = 86.0 mm).
// 2026-11-17 Phase 2 default: FallingFrost's car (r = 16.23 mm, B = 84.8 mm),
// measured with the same straight-100-mm and in-place-180-degree protocol.
static class OdometryCalibration_c {
  // true = calibrated values, false = course defaults (16.0 / 90.0 mm)
  static final boolean USE_CALIBRATED = true;
  // Effective wheel radius in mm (9 straight 100 mm trials, 2026-11-17)
  static final float WHEEL_RADIUS_MM = USE_CALIBRATED ? 16.23 : 16.0;
  // Effective wheel separation in mm (12 in-place 180 degree turns, r/B = 0.19145).
  // Previous car (ass1-odometry-czh, 2026-11-16): 16.21 / 86.0 mm.
  static final float WHEEL_SEPARATION_MM = USE_CALIBRATED ? 84.8 : 90.0;
  // Encoder counts per wheel revolution (not recalibrated)
  static final float COUNTS_PER_REVOLUTION = 358.3;
  // Wheel travel per encoder count in mm (0.28461 calibrated, 0.280578 default)
  static final float MM_PER_COUNT = 2.0 * (float) Math.PI * WHEEL_RADIUS_MM / COUNTS_PER_REVOLUTION;
}
