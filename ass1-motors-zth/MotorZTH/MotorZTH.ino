#include <Wire.h>
#include "Robot.h"
#include "Controller.h"
Robot_c robot;
Controller_c controller;
bool ready = false;
void setup() {
  Serial.begin(115200);
  const bool team_ready = robot.initialise("119");
  // The command is attempted even if team setup failed, but an I2C ACK
  // cannot by itself confirm the physical wheels have stopped.
  const bool stop_requested = robot.setMotorPWM(0, 0);
  ready = team_ready && stop_requested;
  if (!team_ready) Serial.println("# team_initialise_failed");
  if (!stop_requested) Serial.println("# startup_stop_failed");
  if (ready) Serial.printf("# ready,team=119,mode=%d\n", Config::MODE);
}
void loop() { if (ready) controller.update(robot); }
