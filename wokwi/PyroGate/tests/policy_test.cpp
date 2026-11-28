#include <cassert>
#include <cstring>
#include "../sketch/pyrogate_policy.h"

using pyrogate::Command;
using pyrogate::Controller;
using pyrogate::outputs;
using pyrogate::State;

int main() {
  assert(pyrogate::allowsConnectedSource("SAMPLE_PRESET", 'R'));
  assert(pyrogate::allowsConnectedSource("LIVE_AI_UPLOAD", 'Q'));
  assert(pyrogate::allowsConnectedSource("LIVE_AI_UPLOAD", 'H'));
  assert(!pyrogate::allowsConnectedSource("LIVE_AI_UPLOAD", 'R'));
  assert(!pyrogate::allowsConnectedSource("LIVE_AI_UPLOAD", 'X'));
  assert(!pyrogate::allowsConnectedSource("LIVE_AI_WEBCAM", 'Q'));
  assert(!pyrogate::allowsConnectedSource(nullptr, 'Q'));
  Controller gate;
  gate.begin(100);
  assert(outputs(gate.state).angle == 90);
  assert(std::strcmp(gate.apply(Command{'R'}, 110, true, true, false), "NO_OBJECT_REJECTED") == 0);
  assert(std::strcmp(gate.apply(Command{'R'}, 120, true, false, false), "SENSOR_FAULT_REJECTED") == 0);

  assert(gate.apply(Command{'R', 1, 2000, 2000}, 200, true, true, true) == nullptr);
  assert(outputs(gate.state).angle == 180 && outputs(gate.state).green);
  gate.update(2699, false, true, true, true);
  assert(gate.state == State::Recycle);
  gate.update(2700, false, true, true, true);
  assert(gate.state == State::CommFault && outputs(gate.state).yellow);
  assert(outputs(gate.state).angle == 90 && !outputs(gate.state).alarm);
  assert(gate.apply(Command{'P'}, 2710, true, true, true) == nullptr);
  assert(gate.state == State::Idle);

  assert(gate.apply(Command{'Q', 2}, 2800, true, true, true) == nullptr);
  assert(outputs(gate.state).angle == 0 && outputs(gate.state).red && outputs(gate.state).alarm);
  gate.update(2810, true, true, true, true);
  gate.update(2850, false, true, true, true);
  assert(gate.state == State::Estop && outputs(gate.state).angle == 90);
  assert(std::strcmp(gate.apply(Command{'X'}, 2850, false, true, true), "RESET_REJECTED") == 0);
  assert(std::strcmp(gate.apply(Command{'R'}, 2850, true, true, true), "ESTOP_ACTIVE_REJECTED") == 0);
  assert(gate.apply(Command{'X'}, 2850, true, true, true) == nullptr);
  assert(gate.state == State::Idle);

  assert(std::strcmp(gate.apply(Command{'R', 3, 2001, 2000}, 2900, true, true, true), "EXPIRED_CMD") == 0);
  assert(std::strcmp(gate.apply(Command{'R', 2}, 2900, true, true, true), "STALE_SEQ") == 0);
  assert(std::strcmp(gate.apply(Command{'R', 3, 0, 0}, 2900, true, true, true), "INVALID_TTL") == 0);
  assert(gate.apply(Command{'R', 3}, 2900, true, true, true) == nullptr);
  assert(std::strcmp(gate.apply(Command{'Z'}, 2901, true, true, true), "INVALID_CMD") == 0);
  assert(gate.state == State::Hold && !outputs(gate.state).green);
  assert(gate.apply(Command{'R', 4}, 2910, true, true, true) == nullptr);
  gate.update(2920, false, true, false, false);
  assert(gate.state == State::SensorFault && outputs(gate.state).angle == 90);

  Controller bounded;
  assert(bounded.apply(Command{'R'}, UINT32_MAX - 100, true, true, true) == nullptr);
  assert(bounded.apply(Command{'P'}, 1000, true, true, true) == nullptr);
  bounded.update(2398, false, true, true, true);
  assert(bounded.state == State::Recycle);
  bounded.update(2399, false, true, true, true);
  assert(bounded.state == State::Hold);

  Controller connected;
  connected.networkHeartbeat(100);
  assert(connected.applyConnected(Command{'R', 1}, 180, State::Recycle, 200, true, false));
  assert(connected.applyConnected(Command{'R', 1}, 90, State::Recycle, 200, true, true));
  assert(connected.applyConnected(Command{'X', 1}, 90, State::Idle, 200, true, true));
  assert(connected.lastSequence == 0);
  assert(connected.applyConnected(Command{'R', 1, 2000}, 180, State::Recycle, 200, true, true));
  assert(!connected.applyConnected(Command{'R', 2, 500}, 180, State::Recycle, 200, true, true));
  connected.networkHeartbeat(1000);
  connected.update(1699, false, true, true, true);
  assert(connected.state == State::Recycle);
  connected.update(1700, false, true, true, true);
  assert(connected.state == State::Hold);
  assert(connected.applyConnected(Command{'R', 1}, 180, State::Recycle, 1700, true, true));
  assert(connected.applyConnected(Command{'R', 2}, 180, State::Recycle, 1700, true, true));
  connected.update(3499, false, true, true, true);
  assert(connected.state == State::Hold);
  connected.update(3500, false, true, true, true);
  assert(connected.state == State::CommFault);
  connected.networkHeartbeat(3600);
  assert(connected.state == State::Idle);
  connected.update(3700, true, true, true, true);
  connected.networkHeartbeat(3800);
  assert(connected.applyConnected(Command{'R', 3}, 180, State::Recycle, 3800, true, true));
  assert(connected.state == State::Estop);
  assert(!connected.apply(Command{'X'}, 3900, true, true, true));
  assert(connected.state == State::Idle);
  assert(!connected.applyConnected(Command{'Q', 3}, 0, State::Quarantine, 4000, true, true));
  assert(connected.state == State::Quarantine);
  assert(!connected.applyConnected(Command{'H', 4}, 90, State::Hold, 4100, true, true));
  assert(connected.state == State::Hold);
}
