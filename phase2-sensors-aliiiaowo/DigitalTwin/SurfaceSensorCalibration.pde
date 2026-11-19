/**
 * Group 119 / Aliiiaowo: surface-sensor model configuration (2026-11-19).
 * White references and short-term SDs come from three placements on 2026-11-05.
 * This is an offset-only transfer hypothesis, not a calibrated black/grey curve.
 * Use the same mode, seed and parameters throughout a run; restart after edits.
 */
static class SurfaceSensorCalibration_c {
  static final int MODEL_IDEAL = 0;
  static final int MODEL_WHITE_OFFSET = 1;
  static final int MODEL_WHITE_OFFSET_NOISE = 2;
  static final int MODEL_HIERARCHICAL = 3;

  // Default for this integration copy. Select MODEL_IDEAL for the team's control.
  static int MODEL_MODE = MODEL_HIERARCHICAL;
  static long NOISE_SEED = 11901L;
  static final float IDEAL_WHITE_US = 400.0;
  static final float IDEAL_BLACK_US = 2000.0;
  static final float[] WHITE_REFERENCE_US = {974.0, 562.0, 558.5, 520.0, 879.0};
  // Median of the three within-placement SDs; NOT between-placement variation.
  static final float[] WITHIN_SD_US = {14.12457693, 13.91935959, 10.44286691, 9.82715937, 10.94132776};
  // Changes between three independently repositioned white placements.
  // This component is drawn ONCE per sensor/run, not at each control step.
  static final float[] BETWEEN_PLACEMENT_SD_US = {
    24.66948182, 19.13983629, 44.53088816, 35.10816619, 13.44432966
  };

  static void configure(int mode, long seed) {
    if (mode < MODEL_IDEAL || mode > MODEL_HIERARCHICAL) {
      throw new IllegalArgumentException("Unknown sensor model mode: " + mode);
    }
    MODEL_MODE = mode;
    NOISE_SEED = seed;
  }

  static int channelIndex(String name) {
    for (int i=0; i<5; i++) if (name.equals("DN"+(i+1))) return i;
    throw new IllegalArgumentException("Expected DN1..DN5; got " + name);
  }

  static float whiteReference(int channel) {
    return MODEL_MODE == MODEL_IDEAL ? IDEAL_WHITE_US : WHITE_REFERENCE_US[channel];
  }

  static String modelName() {
    if (MODEL_MODE == MODEL_IDEAL) return "ideal";
    if (MODEL_MODE == MODEL_WHITE_OFFSET) return "white_offset_candidate";
    if (MODEL_MODE == MODEL_WHITE_OFFSET_NOISE) return "white_offset_noise_candidate";
    return "aliiiaowo_hierarchical_sensor";
  }
}
