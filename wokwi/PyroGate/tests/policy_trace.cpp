#include <iostream>
#include "../sketch/pyrogate_policy.h"

using namespace pyrogate;

int main() {
  Controller controller;
  controller.begin(0);
  controller.networkHeartbeat(0);
  const auto sample = [&controller](const char* result = nullptr) {
    std::cout << stateName(controller.state) << ' ' << int(outputs(controller.state).angle) << ' '
              << controller.lastSequence << ' ' << (result ? result : "ACCEPTED") << '\n';
  };
  sample(controller.applyConnected(Command{'R', 1}, 180, State::Recycle, 100, true, false));
  sample(controller.applyConnected(Command{'R', 2, 500}, 180, State::Recycle, 200, true, true));
  controller.networkHeartbeat(800);
  controller.update(1699, false, true, true, true);
  sample();
  controller.update(1700, false, true, true, true);
  sample();
  sample(controller.applyConnected(Command{'R', 2}, 180, State::Recycle, 1701, true, true));
  sample(controller.applyConnected(Command{'R', 3, 2000}, 180, State::Recycle, 1701, true, true));
  controller.update(3300, false, true, true, true);
  sample();
  controller.networkHeartbeat(3400);
  controller.update(3500, true, true, true, true);
  sample(controller.applyConnected(Command{'Q', 4}, 0, State::Quarantine, 3501, true, true));
  sample(controller.apply(Command{'X'}, 3600, true, true, true));
  controller.networkHeartbeat(3600);
  controller.update(3700, false, true, false, false);
  sample(controller.applyConnected(Command{'R', 4}, 180, State::Recycle, 3701, false, false));
  controller.update(3800, false, true, true, false);
  sample(controller.applyConnected(Command{'Q', 5}, 0, State::Quarantine, 3801, true, true));
}
