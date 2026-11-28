#include "Controller.h"
#include <stdlib.h>
using namespace Config;

Controller_c::Controller_c() : tick(10), phase(WAIT), trial(0), level(0), sample(0),
  started(0), sampled(0), quiet_since(0), command_ms(0), previous_left(0),
  previous_right(0), quiet_count(0), command(0), baseline(false), released(false) {}
unsigned Controller_c::levels() const {
  if (MODE == 3) return 1U + DEAD_MAX / DEAD_STEP;
  if (MODE == 4) return 1U + (SWEEP_MAX - SWEEP_MIN) / SWEEP_STEP;
  if (MODE == 5) return sizeof(GAIN_LEVELS) / sizeof(GAIN_LEVELS[0]);
  if (MODE == 6) return sizeof(SHAPE_LEVELS) / sizeof(SHAPE_LEVELS[0]);
  return 1;
}
int Controller_c::pwm() const {
  if (MODE == 3) return level * DEAD_STEP;
  if (MODE == 4) return SWEEP_MIN + level * SWEEP_STEP;
  if (MODE == 5) return GAIN_LEVELS[level];
  if (MODE == 6) return SHAPE_LEVELS[level];
  return 0;
}
bool Controller_c::valid() const {
  if (MODE < 1 || MODE > 7 || WHEEL < 0 || WHEEL > 1 ||
      (DIRECTION != 1 && DIRECTION != -1) || !REPEATS) return false;
  if (MODE == 1) return RAMP_MAX > 0 && RAMP_MAX <= 200;
  if (MODE == 2) return abs(MANUAL_PWM) <= 200;
  if (MODE == 3) return DEAD_STEP > 0 && DEAD_MAX > 0 && DEAD_MAX <= 100;
  if (MODE == 4) return SWEEP_STEP > 0 && SWEEP_MIN >= 0 && SWEEP_MAX > SWEEP_MIN && SWEEP_MAX <= 200;
  if (MODE == 5 || MODE == 6) {
    for (unsigned i = 0; i < levels(); ++i) {
      int u = MODE == 5 ? GAIN_LEVELS[i] : SHAPE_LEVELS[i];
      if (u <= 0 || u > 200) return false;
    }
    return true;
  }
  return STEP_LOW > 0 && STEP_HIGH > STEP_LOW && STEP_HIGH <= 200;
}
bool Controller_c::drive(Robot_c &robot, int u) {
  bool ok = MODE == 1 ? robot.setMotorPWM(-u, u) :
    (WHEEL == 0 ? robot.setMotorPWM(u, 0) : robot.setMotorPWM(0, u));
  if (ok) { command = u; command_ms = robot.getMillis(); }
  return ok;
}
void Controller_c::stop(Robot_c &robot, const char *why) {
  bool ok = robot.setMotorPWM(0, 0);
  Serial.printf("# stop,%s,write_ok=%d\n", why, ok ? 1 : 0);
  command = 0; phase = STOP;
}
void Controller_c::next(Robot_c &robot, unsigned long now) {
  if (!robot.setMotorPWM(0, 0)) { stop(robot, "zero_write_failed"); return; }
  command = 0;
  if (++level >= levels()) { level = 0; ++trial; }
  if (trial >= REPEATS) { stop(robot, "complete"); return; }
  phase = REST; started = quiet_since = now; baseline = false;
}
void Controller_c::record(Robot_c &robot, unsigned long now) {
  int32_t l = robot.getLeftEncoderCount(), r = robot.getRightEncoderCount();
  if (!baseline) { previous_left = l; previous_right = r; sampled = now; baseline = true; return; }
  unsigned long dt = now - sampled;
  if (dt < (MODE == 7 ? 10UL : SAMPLE)) return;
  float vl = (float)((int64_t)l - previous_left) * 1000.0f / dt;
  float vr = (float)((int64_t)r - previous_right) * 1000.0f / dt;
  Serial.printf("%d,%d,%u,%u,%u,%lu,%lu,%d,%d,%ld,%ld,%lu,%.3f,%.3f\n",
    MODE, (int)phase, trial + 1, level + 1, ++sample, now, command_ms,
    command, WHEEL, (long)l, (long)r, dt, vl, vr);
  previous_left = l; previous_right = r; sampled = now;
}
void Controller_c::update(Robot_c &robot) {
  unsigned long now = robot.getMillis();
  if (!tick.isReady(now)) return;
  tick.resetTimer(now);
  if (phase == STOP) {
    if (robot.setMotorPWM(0, 0)) { phase = WAIT; released = false; }
    return;
  }
  bool pressed = robot.isButtonPressed();
  if (phase == WAIT) {
    if (digitalRead(3) == HIGH) released = true;
    if (!pressed || !released) return;
    released = false;
    if (!valid()) { stop(robot, "invalid_config"); return; }
    if (!robot.setMotorPWM(0, 0)) { stop(robot, "zero_write_failed"); return; }
    trial = level = sample = 0; command = 0; baseline = false;
    started = quiet_since = now;
    phase = (MODE == 1 || MODE == 2) ? MEASURE : REST;
    Serial.println("mode,phase,trial,level,sample,time_ms,command_ms,pwm,wheel,left_count,right_count,dt_ms,left_cps,right_cps");
    return;
  }
  if (digitalRead(3) == HIGH) released = true;
  if (pressed && released) { released = false; stop(robot, "operator_abort"); return; }
  if (!robot.getEncoders()) { stop(robot, "encoder_read_failed"); return; }
  now = robot.getMillis();
  if (MODE == 1) {
    unsigned long elapsed = now - started;
    if (elapsed >= 3000) { stop(robot, "complete"); return; }
    int u = elapsed <= 1500 ? RAMP_MAX * elapsed / 1500UL : RAMP_MAX * (3000UL - elapsed) / 1500UL;
    if (u != command && !drive(robot, u)) { stop(robot, "write_failed"); return; }
    record(robot, now); return;
  }
  if (MODE == 2) {
    if (command != MANUAL_PWM && !drive(robot, MANUAL_PWM)) { stop(robot, "write_failed"); return; }
    record(robot, now);
    if (now - started >= 10000) stop(robot, "complete");
    return;
  }
  if (phase == REST) {
    int32_t c = WHEEL == 0 ? robot.getLeftEncoderCount() : robot.getRightEncoderCount();
    if (!baseline) { quiet_count = c; quiet_since = now; baseline = true; }
    if (c != quiet_count) { quiet_count = c; quiet_since = now; }
    if (now - started >= REST_TIMEOUT) { stop(robot, "rest_timeout"); return; }
    if (now - started < Config::REST || now - quiet_since < QUIET) return;
    int u = MODE == 7 ? (trial % 2 == 0 ? STEP_LOW : STEP_HIGH) : pwm();
    if (!drive(robot, DIRECTION * u)) { stop(robot, "write_failed"); return; }
    started = robot.getMillis(); baseline = false; sample = 0;
    phase = MODE == 3 ? MEASURE : MODE == 7 ? INITIAL : SETTLE;
    return;
  }
  if (phase == SETTLE) {
    if (now - started >= Config::SETTLE) { phase = MEASURE; started = now; baseline = false; }
    return;
  }
  if (MODE == 7 && phase == INITIAL && now - started >= Config::INITIAL) {
    int u = trial % 2 == 0 ? STEP_HIGH : STEP_LOW;
    if (!drive(robot, DIRECTION * u)) { stop(robot, "step_write_failed"); return; }
    phase = FINAL; started = robot.getMillis(); baseline = false; return;
  }
  record(robot, now);
  if (MODE == 7 && phase == FINAL && now - started >= Config::FINAL) next(robot, now);
  else if (MODE != 7 && phase == MEASURE && now - started >= Config::MEASURE) next(robot, now);
}
