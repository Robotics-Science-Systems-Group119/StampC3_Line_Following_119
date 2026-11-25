/**
 * Group 119 surface-sensor model configuration.
 *
 * Modes 0-3 are Aliiiaowo's 2026-11-19 point model. They are retained
 * unchanged so the 36-run evidence and its A/B can be reproduced.
 *
 * Mode 4 is FallingFrost's 2026-11-25 model: the measured per-channel white
 * references and noise, plus a 15.6 mm spatial footprint measured as an
 * exploratory drag across the 1-14 mm strips. The grey/black span remains the
 * nominal 1600 us hypothesis: the saturation run did not reach a clean
 * plateau, so no per-channel black end is fitted here.
 *
 * Footprint caveat: only DN4 was measured. The same diameter is applied to all
 * five channels as a first hypothesis; the controlled Exercise 07 scan remains
 * future work.
 */
static class SurfaceSensorCalibration_c {
  static final int MODEL_IDEAL = 0;
  static final int MODEL_WHITE_OFFSET = 1;
  static final int MODEL_WHITE_OFFSET_NOISE = 2;
  static final int MODEL_HIERARCHICAL = 3;
  static final int MODEL_MEASURED_FOOTPRINT = 4;

  // Default: the car used for the Phase 2 experiments (FallingFrost).
  static int MODEL_MODE = MODEL_MEASURED_FOOTPRINT;
  static long NOISE_SEED = 11901L;

  static final float IDEAL_WHITE_US = 400.0;
  static final float IDEAL_BLACK_US = 2000.0;
  static final float NOMINAL_SPAN_US = 1600.0;

  // Aliiiaowo / 2026-11-19, modes 1-3. Retained unchanged.
  static final float[] WHITE_REFERENCE_US = {974.0, 562.0, 558.5, 520.0, 879.0};
  // Median of the three within-placement SDs; NOT between-placement variation.
  static final float[] WITHIN_SD_US = {14.12457693, 13.91935959, 10.44286691, 9.82715937, 10.94132776};
  // Changes between three independently repositioned white placements.
  static final float[] BETWEEN_PLACEMENT_SD_US = {
    24.66948182, 19.13983629, 44.53088816, 35.10816619, 13.44432966
  };

  // FallingFrost / 2026-11-25, mode 4. Three independent white placements.
  static final float[] MEASURED_WHITE_REFERENCE_US = {760.0, 455.5, 645.0, 596.0, 872.0};
  static final float[] MEASURED_WITHIN_SD_US = {15.8, 10.5, 11.8, 10.8, 12.1};
  static final float[] MEASURED_BETWEEN_PLACEMENT_SD_US = {
    42.9, 41.2, 65.1, 58.8, 41.2
  };
  // Effective spatial footprint diameter (DN4, exploratory 1-14 mm drag).
  static final float FOOTPRINT_MM = 15.6;

  static void configure(int mode, long seed) {
    if (mode < MODEL_IDEAL || mode > MODEL_MEASURED_FOOTPRINT) {
      throw new IllegalArgumentException("Unknown sensor model mode: " + mode);
    }
    MODEL_MODE = mode;
    NOISE_SEED = seed;
  }

  static int channelIndex(String name) {
    for (int i=0; i<5; i++) if (name.equals("DN"+(i+1))) return i;
    throw new IllegalArgumentException("Expected DN1..DN5; got " + name);
  }

  static boolean usesMeasuredCar() {
    return MODEL_MODE == MODEL_MEASURED_FOOTPRINT;
  }

  static float whiteReference(int channel) {
    if (MODEL_MODE == MODEL_IDEAL) return IDEAL_WHITE_US;
    return (usesMeasuredCar() ? MEASURED_WHITE_REFERENCE_US : WHITE_REFERENCE_US)[channel];
  }

  static float withinSd(int channel) {
    return (usesMeasuredCar() ? MEASURED_WITHIN_SD_US : WITHIN_SD_US)[channel];
  }

  static float betweenPlacementSd(int channel) {
    return (usesMeasuredCar()
      ? MEASURED_BETWEEN_PLACEMENT_SD_US
      : BETWEEN_PLACEMENT_SD_US)[channel];
  }

  static float footprintMm() {
    return usesMeasuredCar() ? FOOTPRINT_MM : 0.0;
  }

  static String modelName() {
    if (MODEL_MODE == MODEL_IDEAL) return "ideal";
    if (MODEL_MODE == MODEL_WHITE_OFFSET) return "white_offset_candidate";
    if (MODEL_MODE == MODEL_WHITE_OFFSET_NOISE) return "white_offset_noise_candidate";
    if (MODEL_MODE == MODEL_MEASURED_FOOTPRINT) return "measured_footprint_15p6";
    return "aliiiaowo_hierarchical_sensor";
  }
}
