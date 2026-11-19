/** Execute the actual team robot/controller classes with fixed 10 ms steps.
 * No renderer, network, UI frame clock, or substitute Python physics is used.
 */
public static void main(String[] args) {
  try {
    SensorABHarness experiment = new SensorABHarness();
    experiment.g = new PGraphics();
    experiment.g.colorMode(RGB, 255);
    experiment.runSuite(args);
  } catch (Exception error) {
    throw new RuntimeException(error);
  }
}

// PApplet's normal file resolver requires an initialised sketch window.
// The decoder is still Processing's own; only the absolute local input stream
// is supplied here so the same decoder can run without a window lifecycle.
public java.io.InputStream createInputRaw(String filename) {
  try {
    return new java.io.BufferedInputStream(new java.io.FileInputStream(filename));
  } catch (java.io.IOException error) {
    throw new RuntimeException(error);
  }
}

void require(boolean condition, String message) {
  if (!condition) throw new IllegalStateException(message);
}

void sensorChecks() {
  PImage white = new PImage(256,256,RGB);
  PImage black = new PImage(256,256,RGB);
  java.util.Arrays.fill(white.pixels,0xffffffff);
  java.util.Arrays.fill(black.pixels,0xff000000);
  for (int mode=0; mode<=1; mode++) {
    SurfaceSensorCalibration_c.configure(mode,11901L);
    for (int i=0; i<5; i++) {
      SurfaceSensorModel_c sensor = new SurfaceSensorModel_c("DN"+(i+1),45,0);
      float expected = SurfaceSensorCalibration_c.whiteReference(i);
      require(abs(sensor.sample(white,0,0,0,0,0)-expected)<0.001,"White endpoint mismatch");
      require(abs(sensor.sample(black,0,0,0,0,0)-(expected+1600))<0.001,"Offset/span mismatch");
      require(abs(sensor.sample(white,0,0,10000,0,0)-expected)<0.001,"Outside-image white mismatch");
    }
  }
  SurfaceSensorCalibration_c.configure(2,11901L);
  for (int i=0; i<5; i++) {
    SurfaceSensorModel_c first = new SurfaceSensorModel_c("DN"+(i+1),45,0);
    SurfaceSensorModel_c same = new SurfaceSensorModel_c("DN"+(i+1),45,0);
    double sum=0, sumSquares=0;
    int count=10000;
    for (int n=0; n<count; n++) {
      float value=first.sample(white,0,0,0,0,0);
      require(value==same.sample(white,0,0,0,0,0),"Seed replay differs");
      double error=value-SurfaceSensorCalibration_c.WHITE_REFERENCE_US[i];
      sum+=error; sumSquares+=error*error;
    }
    double mean=sum/count;
    double sd=Math.sqrt((sumSquares-sum*sum/count)/(count-1));
    double expected=SurfaceSensorCalibration_c.WITHIN_SD_US[i];
    require(Math.abs(mean)<6*expected/Math.sqrt(count),"Noise mean drift");
    require(Math.abs(sd/expected-1)<0.04,"Noise scale mismatch");
  }
  SurfaceSensorCalibration_c.configure(3,11901L);
  for (int i=0; i<5; i++) {
    SurfaceSensorModel_c first = new SurfaceSensorModel_c("DN"+(i+1),45,0);
    SurfaceSensorModel_c same = new SurfaceSensorModel_c("DN"+(i+1),45,0);
    double total=0;
    float runOffset=first.placementBias;
    for (int n=0; n<10000; n++) {
      float value=first.sample(white,0,0,0,0,0);
      require(value==same.sample(white,0,0,0,0,0),"Hierarchical seeded replay differs");
      require(first.placementBias==runOffset,"Run offset changed within a run");
      total+=value;
    }
    double expected=SurfaceSensorCalibration_c.WHITE_REFERENCE_US[i]+runOffset;
    require(Math.abs(total/10000-expected)<6*SurfaceSensorCalibration_c.WITHIN_SD_US[i]/100,
      "Fast noise did not average around the persistent run bias");
  }
  println("CHECKS_PASS: endpoints, outside-map response, seeded replay, noise mean/SD, persistent run bias");
}

void runSuite(String[] args) throws Exception {
  require(args.length==3,"Expected map path, output folder, original-reference flag");
  // Use the same decoder as the GUI. ImageIO -> BufferedImage -> PImage
  // changes grayscale-PNG edge values through colour-space conversion.
  PImage mapImage=loadImage(args[0]);
  require(mapImage!=null,"Processing could not load the surface map");
  java.io.File out=new java.io.File(args[1]);
  require(out.isDirectory(),"Output folder must already exist");
  boolean originalReference=Boolean.parseBoolean(args[2]);
  if (!originalReference) sensorChecks();
  int[] pwmValues={45,55,65};
  for (int basePwm:pwmValues) {
    for (int mode=0; mode<=(originalReference?0:3); mode++) {
      int repeats=mode>=2?5:1;
      for (int replicate=0; replicate<repeats; replicate++) {
        long seed=11901L+replicate;
        runOne(mapImage,out,basePwm,mode,seed);
      }
    }
  }
  println("SUITE_PASS");
}

void runOne(PImage mapImage, java.io.File folder, int basePwm, int mode, long seed) throws Exception {
  SurfaceSensorCalibration_c.configure(mode,seed);
  Robot_c robot=new Robot_c(OdometryCalibration_c.WHEEL_RADIUS_MM,
    OdometryCalibration_c.WHEEL_SEPARATION_MM,mapImage,135,0);
  Controller_c controller=new Controller_c();
  // The copied test controller only makes this field writable. Its logic is unchanged.
  controller.BASE_PWM=basePwm;
  controller.setSignal(1);
  String name="sensor"+mode+"-pwm"+basePwm+"-seed"+seed+".csv";
  java.io.File target=new java.io.File(folder,name);
  require(!target.exists(),"Refusing to overwrite "+target);
  PrintWriter output=new PrintWriter(target,"UTF-8");
  output.println("simulation_time_ms,pose_x_mm,pose_y_mm,pose_theta_rad,left_pwm,right_pwm,left_speed_mm_s,right_speed_mm_s,left_encoder_count,right_encoder_count,surface_0,surface_1,surface_2,surface_3,surface_4,controller_mode,start_signal,sensor_pose_x_mm,sensor_pose_y_mm,sensor_pose_theta_rad");
  for (int step=0; step<3000; step++) {
    float sensorX=robot.odometry.pose.x, sensorY=robot.odometry.pose.y,
      sensorTheta=robot.odometry.pose.theta;
    robot.advanceTime(10);
    controller.update(robot);
    robot.updatePhysics(10);
    output.println(robot.getMillis()+","+robot.odometry.pose.x+","+robot.odometry.pose.y+","+
      robot.odometry.pose.theta+","+robot.motors.left.pwm+","+robot.motors.right.pwm+","+
      (robot.motors.left.speedMmPerMs*1000)+","+(robot.motors.right.speedMmPerMs*1000)+","+
      robot.odometry.encoders.left+","+robot.odometry.encoders.right+","+
      robot.surface.reading[0]+","+robot.surface.reading[1]+","+robot.surface.reading[2]+","+
      robot.surface.reading[3]+","+robot.surface.reading[4]+","+controller.mode+","+
      controller.getSignal()+","+sensorX+","+sensorY+","+sensorTheta);
  }
  output.close();
  println("RECORDED "+name);
}
