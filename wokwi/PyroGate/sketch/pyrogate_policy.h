#pragma once

#include <stdint.h>
#include <string.h>

namespace pyrogate {
constexpr uint32_t WATCHDOG_MS = 2500;
constexpr uint32_t COMMAND_TTL_MS = 2000;

inline bool allowsConnectedSource(const char* source, char code) {
  return source && (strcmp(source, "SAMPLE_PRESET") == 0 ||
                    (strcmp(source, "LIVE_AI_UPLOAD") == 0 && (code == 'Q' || code == 'H')));
}

enum class State { Idle, Recycle, Quarantine, Hold, CommFault, Estop, SensorFault };

inline const char* stateName(State state) {
  switch (state) {
    case State::Idle: return "IDLE";
    case State::Recycle: return "ALLOW_RECYCLE";
    case State::Quarantine: return "DIVERT_QUARANTINE";
    case State::Hold: return "RESCAN_HOLD";
    case State::CommFault: return "COMM_FAULT_SAFE";
    case State::Estop: return "EMERGENCY_STOP";
    case State::SensorFault: return "SENSOR_FAULT";
  }
  return "RESCAN_HOLD";
}

struct Outputs {
  uint8_t angle;
  bool red;
  bool green;
  bool yellow;
  bool alarm;
};

inline Outputs outputs(State state) {
  switch (state) {
    case State::Recycle: return {180, false, true, false, false};
    case State::Quarantine: return {0, true, false, false, true};
    case State::Estop: return {90, true, false, false, true};
    case State::Idle: return {90, false, false, false, false};
    default: return {90, false, false, true, false};
  }
}

struct Command {
  char code;
  uint64_t sequence = 0;
  uint32_t ageMs = 0;
  uint32_t ttlMs = COMMAND_TTL_MS;
};

class Controller {
public:
  State state = State::Idle;
  uint64_t lastSequence = 0;

  void begin(uint32_t now) { lastComm = now; }

  void networkHeartbeat(uint32_t now, bool sensorKnown = false, bool sensorOK = false) {
    lastComm = now;
    linkActive = true;
    if (state == State::CommFault) state = sensorKnown && !sensorOK ? State::SensorFault : State::Idle;
  }

  void update(uint32_t now, bool estop, bool sensorKnown, bool sensorOK, bool objectPresent) {
    if (estop) state = State::Estop;
    if (state == State::Estop) return;
    if (linkActive && now - lastComm >= WATCHDOG_MS) {
      state = State::CommFault;
      return;
    }
    if (state == State::CommFault) return;
    if (sensorKnown && !sensorOK) {
      state = State::SensorFault;
    } else if (state == State::SensorFault) {
      state = State::Idle;
    } else if (state == State::Recycle || state == State::Quarantine) {
      if (!objectPresent || now - lastActuation >= actuationDwell) state = State::Hold;
    }
  }

  const char* reject(const char* reason) {
    if (state == State::Recycle) state = State::Hold;
    return reason;
  }

  const char* apply(Command command, uint32_t now, bool released, bool sensorOK, bool objectPresent) {
    const char code = command.code;
    if (code != 'Q' && code != 'R' && code != 'H' && code != 'E' && code != 'X' && code != 'P') {
      return reject("INVALID_CMD");
    }
    if (command.ttlMs == 0 || command.ttlMs > COMMAND_TTL_MS) return reject("INVALID_TTL");
    if (command.ageMs > command.ttlMs) return reject("EXPIRED_CMD");
    if (command.sequence && command.sequence <= lastSequence) return reject("STALE_SEQ");
    if (state == State::Estop && code != 'X' && code != 'E' && code != 'P') return "ESTOP_ACTIVE_REJECTED";
    if (code == 'X' && (!released || state != State::Estop)) return "RESET_REJECTED";
    if (code == 'R' && !sensorOK) return reject("SENSOR_FAULT_REJECTED");
    if (code == 'R' && !objectPresent) return reject("NO_OBJECT_REJECTED");

    if (command.sequence) lastSequence = command.sequence;
    lastComm = now;
    if (code == 'X') {
      state = State::Idle;
      linkActive = false;
    } else if (code == 'E') {
      state = State::Estop;
    } else {
      linkActive = true;
      if (code == 'P') {
        if (state == State::CommFault) state = sensorOK ? State::Idle : State::SensorFault;
      } else if (code == 'H') {
        state = State::Hold;
      } else {
        state = code == 'Q' ? State::Quarantine : State::Recycle;
        lastActuation = now;
        actuationDwell = WATCHDOG_MS;
      }
    }
    return nullptr;
  }

  const char* applyConnected(Command command, uint8_t angle, State requested, uint32_t now,
                             bool sensorOK, bool objectPresent) {
    const State expected = command.code == 'Q' ? State::Quarantine :
                           command.code == 'R' ? State::Recycle : State::Hold;
    if ((command.code != 'Q' && command.code != 'R' && command.code != 'H') ||
        command.sequence == 0 || requested != expected || angle != outputs(expected).angle ||
        command.ttlMs == 0 || command.ttlMs > COMMAND_TTL_MS) {
      return reject("INVALID_CMD");
    }
    if (command.ageMs >= command.ttlMs) return reject("EXPIRED_CMD");
    const char* error = apply(command, now, false, sensorOK, objectPresent);
    if (!error) actuationDwell = command.ttlMs - command.ageMs;
    return error;
  }

private:
  uint32_t lastComm = 0;
  uint32_t lastActuation = 0;
  uint32_t actuationDwell = WATCHDOG_MS;
  bool linkActive = false;
};
}
