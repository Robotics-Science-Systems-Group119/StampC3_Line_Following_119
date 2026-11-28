#pragma once
#include "Robot.h"
#include "TaskTimer.h"

namespace Config {
constexpr int MODE = 4; // 1..7; selects the active motor exercise
constexpr int WHEEL = 1; // 0 left; 1 right
constexpr int DIRECTION = 1;
constexpr int MANUAL_PWM = 30;
constexpr int RAMP_MAX = 0;
constexpr int DEAD_MAX = 50, DEAD_STEP = 5;
constexpr int SWEEP_MIN = 40, SWEEP_MAX = 80, SWEEP_STEP = 10;
constexpr int GAIN_LEVELS[] = {0, 0, 0, 0};
constexpr int SHAPE_LEVELS[] = {0, 0, 0, 0};
constexpr int STEP_LOW = 0, STEP_HIGH = 0;
constexpr unsigned REPEATS = 3;
constexpr unsigned long REST = 1000, QUIET = 500, REST_TIMEOUT = 5000;
constexpr unsigned long SETTLE = 1000, MEASURE = 1000, SAMPLE = 50;
constexpr unsigned long INITIAL = 1500, FINAL = 2000;
}
class Controller_c {
public:
  Controller_c();
  void update(Robot_c &robot);
private:
  enum Phase { WAIT, REST, SETTLE, MEASURE, INITIAL, FINAL, STOP };
  TaskTimer_c tick;
  Phase phase;
  unsigned trial, level, sample;
  unsigned long started, sampled, quiet_since, command_ms;
  int32_t previous_left, previous_right, quiet_count;
  int command;
  bool baseline, released;
  bool valid() const;
  unsigned levels() const;
  int pwm() const;
  bool drive(Robot_c &robot, int value);
  void stop(Robot_c &robot, const char *reason);
  void next(Robot_c &robot, unsigned long now);
  void record(Robot_c &robot, unsigned long now);
};
