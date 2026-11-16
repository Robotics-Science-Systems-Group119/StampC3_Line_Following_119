// Odometry geometry shared by the simulator and the motor model (source: ass1-odometry-czh, 2026-11-16)
static class OdometryCalibration_c {
  // true = calibrated values, false = course defaults (16.0 / 90.0 mm)
  static final boolean USE_CALIBRATED = true;
  // Effective wheel radius in mm (5 straight 100 mm trials)
  static final float WHEEL_RADIUS_MM = USE_CALIBRATED ? 16.21 : 16.0;
  // Effective wheel separation in mm (10 in-place 180 degree turns with r = 16.21)
  static final float WHEEL_SEPARATION_MM = USE_CALIBRATED ? 86.0 : 90.0;
  // Encoder counts per wheel revolution (not recalibrated)
  static final float COUNTS_PER_REVOLUTION = 358.3;
  // Wheel travel per encoder count in mm (0.284260 calibrated, 0.280578 default)
  static final float MM_PER_COUNT = 2.0 * (float) Math.PI * WHEEL_RADIUS_MM / COUNTS_PER_REVOLUTION;
}
