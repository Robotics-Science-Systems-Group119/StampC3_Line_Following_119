/** @brief Cached five-channel surface-sensor data exposed to the controller. */
class RobotSurface_c {
  float[] reading = {400, 400, 400, 400, 400};
}

/**
 * @brief Aliiiaowo's channel-specific response and noise model.
 * @details Local coordinates are in mm in the robot frame. The source image
 * is treated as 1 pixel per mm, centred on its configured world offset, with
 * image y inverted relative to world y. The measured white reference and
 * within-placement noise and optional persistent run bias are applied to
 * the point-sampling input. Run bias represents observed repositioning variation.
 * The grey-response span remains a hypothesis; see SurfaceSensorCalibration.
 */
class SurfaceSensorModel_c {
  String name;
  float localX;
  float localY;
  final int channelIndex;
  final java.util.Random channelNoise;
  final float placementBias;

  /**
   * @param nameIn Human-readable channel name, such as DN1.
   * @param radiusMm Sensor distance from the robot centre, in mm.
   * @param angleDegrees Sensor angle in the robot frame, in degrees.
   */
  SurfaceSensorModel_c(String nameIn, float radiusMm, float angleDegrees) {
    name = nameIn;
    channelIndex = SurfaceSensorCalibration_c.channelIndex(nameIn);
    channelNoise = new java.util.Random(SurfaceSensorCalibration_c.NOISE_SEED
      + 104729L * channelIndex);
    java.util.Random placementNoise = new java.util.Random(
      SurfaceSensorCalibration_c.NOISE_SEED ^ 0x5DEECE66DL ^ (104729L * channelIndex));
    placementBias = (float) placementNoise.nextGaussian()
      * SurfaceSensorCalibration_c.BETWEEN_PLACEMENT_SD_US[channelIndex];
    localX = radiusMm * cos(radians(angleDegrees));
    localY = radiusMm * sin(radians(angleDegrees));
  }

  /**
   * @brief Converts image brightness to the selected channel response model.
   * @param image Surface image, centred on the supplied world offset.
   * @param surfaceOffsetX Surface-image x offset in world millimetres.
   * @param surfaceOffsetY Surface-image y offset in world millimetres.
   * @param robotX Robot x position in mm.
   * @param robotY Robot y position in mm.
   * @param robotTheta Robot heading in radians.
   * @return Ideal-mode response, or the channel white-offset/noise response.
   */
  float sample(PImage image, float surfaceOffsetX, float surfaceOffsetY,
    float robotX, float robotY, float robotTheta) {
    float ideal = sampleIdeal(image, surfaceOffsetX, surfaceOffsetY,
      robotX, robotY, robotTheta);
    // Mode 0 is the unmodified ideal output, including outside-image samples.
    if (SurfaceSensorCalibration_c.MODEL_MODE == SurfaceSensorCalibration_c.MODEL_IDEAL) {
      return ideal;
    }
    float value = ideal + SurfaceSensorCalibration_c.WHITE_REFERENCE_US[channelIndex]
      - SurfaceSensorCalibration_c.IDEAL_WHITE_US;
    if (SurfaceSensorCalibration_c.MODEL_MODE == SurfaceSensorCalibration_c.MODEL_HIERARCHICAL) {
      value += placementBias;
    }
    if (SurfaceSensorCalibration_c.MODEL_MODE >= SurfaceSensorCalibration_c.MODEL_WHITE_OFFSET_NOISE) {
      value += (float) channelNoise.nextGaussian()
        * SurfaceSensorCalibration_c.WITHIN_SD_US[channelIndex];
    }
    // No upper saturation value has been calibrated. Do not invent one.
    return max(0.0, value);
  }

  /** Original ideal point sampler retained as the controlled reference. */
  float sampleIdeal(PImage image, float surfaceOffsetX, float surfaceOffsetY,
    float robotX, float robotY, float robotTheta) {
    float worldX = robotX + localX * cos(robotTheta) - localY * sin(robotTheta);
    float worldY = robotY + localX * sin(robotTheta) + localY * cos(robotTheta);
    int pixelX = floor(image.width / 2.0 + worldX - surfaceOffsetX);
    int pixelY = floor(image.height / 2.0 - worldY + surfaceOffsetY);
    if (pixelX < 0 || pixelX >= image.width || pixelY < 0 || pixelY >= image.height) {
      return 400;
    }
    return map(brightness(image.get(pixelX, pixelY)), 0, 255, 2000, 400);
  }

  /** @brief Draws a small sensor marker in the robot frame.
   * @param reading Current channel reading, used to set marker shade.
   */
  void draw(float reading) {
    pushStyle();
    float white = SurfaceSensorCalibration_c.whiteReference(channelIndex);
    fill(constrain(map(reading, white, white + 1600.0, 220, 20), 20, 220));
    stroke(20);
    rectMode(CENTER);
    rect(localX, localY, 3, 3);
    popStyle();
  }
}
