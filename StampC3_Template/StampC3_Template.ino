#include <Wire.h>

#include "RobotWifiAP.h"

/** @brief WiFi access-point and TCP server used for optional telemetry. */
#if __has_include("Secrets.h")
#include "Secrets.h"
#else
#define STAMPC3_WIFI_SSID "StampC3-hbx"
#define STAMPC3_WIFI_PASSWORD "CHANGE_ME"
#endif

RobotWifiAP_c server(STAMPC3_WIFI_SSID, STAMPC3_WIFI_PASSWORD, 80);

#include "Robot.h"
#include "RobotIMU.h"
#include "Controller.h"


/** @brief Hardware-facing interface to the Pololu robot. */
Robot_c robot;
/** @brief Direct interface to the 3Pi+ accelerometer, gyro, and magnetometer. */
RobotIMU_c imu;
/** @brief Supplied nominal line-following controller. */
Controller_c controller;


/** @brief Initialises serial, WiFi, IMU, and the supplied robot-controller baseline. */
void setup() {

  Serial.begin(115200);
  server.begin();

  // Phase 2 uses the team middleware configuration. The measured motor model
  // in DigitalTwin/MotorsModel.pde was collected with the same team name, so
  // the real robot and the twin must use the same middleware plant.
  robot.initialise("119");
//  robot.initialise();  // course baseline without middleware


  // Robot_c starts the shared I2C bus before RobotIMU_c uses it. IMU readings
  // come directly from the sensor ICs and do not pass through the middleware.
  if (!imu.initialise() ) {
    Serial.println("Warning: LSM6DS33 IMU was not detected.");
    robot.setLED( 90, 50, 0, 100 ); // orange warning
  }

}


/** @brief Maintains telemetry transport and runs the controller repeatedly. */
void loop() {
  // Accept or maintain the optional Processing telemetry connection. The
  // controller continues to run even when no client is connected.
  server.update();

  
  // Run an iteration of the robot controller code.
  // Develop controller routines in Controller.cpp; edit parameters in Controller.h.
  controller.update(robot, server);

}


