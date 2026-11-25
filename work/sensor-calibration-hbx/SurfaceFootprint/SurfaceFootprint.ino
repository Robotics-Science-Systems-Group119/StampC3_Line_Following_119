#include <Wire.h>

#include "RobotWifiAP.h"

/** @brief WiFi access-point and TCP server used for optional telemetry. */
RobotWifiAP_c server("RSS119-Demo", "example-password-119", 80);

#include "Robot.h"
#include "RobotIMU.h"
#include "Controller.h"


/** @brief Hardware-facing interface to the Pololu robot. */
Robot_c robot;
/** @brief Direct interface to the 3Pi+ accelerometer, gyro, and magnetometer. */
RobotIMU_c imu;
/** @brief Supplied nominal line-following controller. */
Controller_c controller;


/** @brief Initialises the robot and prints the Footprint recording instructions. */
void setup() {

  Serial.begin(115200);
  if (!robot.initialise("119")) {
    Serial.println("# Warning: robot did not acknowledge team name 119.");
  }
  robot.setMotorPWM(0, 0);


  // Robot_c starts the shared I2C bus before RobotIMU_c uses it. IMU readings
  // come directly from the sensor ICs and do not pass through the middleware.
  if (!imu.initialise() ) {
    Serial.println("# Warning: LSM6DS33 IMU was not detected.");
    robot.setLED( 90, 50, 0, 100 ); // orange warning
  }

  Serial.println("# Footprint commands:");
  Serial.println("#   W / B = white / black reference batch");
  Serial.println("#   T<n>  = set trial_num for a traverse");
  Serial.println("#   F,<width_mm>,increasing|decreasing,<position_mm> = footprint batch");
  Serial.println("#   C = toggle continuous 10 ms stream (timestamp,s0..s4)");
  Serial.println("# Then press the StampC3 button; each batch records 50 snapshots.");
}


/** @brief Runs the stationary Offset experiment controller. */
void loop() {
  // Run an iteration of the robot controller code.
  // Develop controller routines in Controller.cpp; edit parameters in Controller.h.
  controller.update(robot, server);

}
