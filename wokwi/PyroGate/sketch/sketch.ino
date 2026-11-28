#include <ArduinoJson.h>
#include <Adafruit_SSD1306.h>
#include <ESP32Servo.h>
#include <Wire.h>
#include "pyrogate_policy.h"
#include "connected_transport.h"

using namespace pyrogate;

constexpr uint8_t TRIG = 4, ECHO = 5, SERVO = 18;
constexpr uint8_t RED = 25, GREEN = 26, YELLOW = 27, BUZZER = 14, ESTOP = 33;
constexpr uint8_t SDA_PIN = 21, SCL_PIN = 22;
constexpr uint32_t PING_MS = 120, ECHO_TIMEOUT_US = 25000;

Controller controller;
Servo flap;
Adafruit_SSD1306 display(128, 64, &Wire, -1);
bool oledReady = false;
bool alarmActive = false, buzzerOn = false;
volatile bool stopInterrupt = false;
uint32_t releasedSince = 0, lastPing = 0, pingStarted = 0;
bool stopWasDown = false, awaitingEcho = false;
bool sensorKnown = false, sensorOK = false, objectPresent = false;
float distanceCm = 0;
#ifdef PYROGATE_CONNECTED
constexpr char OPERATING_MODE[] = "CONNECTED_WOKWI";
connected::Ack networkAck;
#else
constexpr char OPERATING_MODE[] = "STANDALONE";
#endif
portMUX_TYPE echoLock = portMUX_INITIALIZER_UNLOCKED;
volatile uint32_t echoStart = 0, echoWidth = 0;
volatile bool echoHigh = false, echoComplete = false;

void IRAM_ATTR onEstop() { stopInterrupt = true; }

void IRAM_ATTR onEcho() {
  const uint32_t now = micros();
  const bool high = digitalRead(ECHO);
  portENTER_CRITICAL_ISR(&echoLock);
  if (high) {
    echoHigh = true;
    echoStart = now;
  } else if (echoHigh) {
    echoHigh = false;
    echoWidth = now - echoStart;
    echoComplete = true;
  }
  portEXIT_CRITICAL_ISR(&echoLock);
}

void emit(const char* event, const char* detail = nullptr) {
  JsonDocument doc;
  doc["event"] = event;
  doc["mode"] = OPERATING_MODE;
  doc["state"] = stateName(controller.state);
  doc["servo_deg"] = outputs(controller.state).angle;
  doc["estop"] = controller.state == State::Estop;
  doc["last_cmd_seq"] = controller.lastSequence;
  if (sensorOK) doc["distance_cm"] = distanceCm;
  else doc["distance_cm"] = nullptr;
  if (detail) doc["detail"] = detail;
  char json[240];
  size_t size = serializeJson(doc, json, sizeof(json) - 1);
  // Keep diagnostics from blocking the control loop when the serial consumer is slow.
  if (size < sizeof(json) - 1) {
    json[size++] = '\n';
    if (Serial.availableForWrite() >= static_cast<int>(size)) {
      Serial.write(reinterpret_cast<const uint8_t*>(json), size);
    }
  }
}

void driveOutputs() {
  const Outputs value = outputs(controller.state);
  flap.write(value.angle);
  digitalWrite(RED, value.red);
  digitalWrite(GREEN, value.green);
  digitalWrite(YELLOW, value.yellow);
  alarmActive = value.alarm;
  if (!alarmActive) {
    digitalWrite(BUZZER, LOW);
    if (buzzerOn) noTone(BUZZER);
    buzzerOn = false;
  }
}

void reportChange(State prior) {
  if (prior == controller.state) return;
  driveOutputs();
  const char* event = controller.state == State::CommFault ? "WATCHDOG_TIMEOUT" :
                      controller.state == State::Estop ? "ESTOP_TRIGGERED" : "STATE_CHANGE";
  emit(event);
}

void readSonar(uint32_t now) {
  if (awaitingEcho) {
    portENTER_CRITICAL(&echoLock);
    const bool complete = echoComplete;
    const uint32_t width = echoWidth;
    portEXIT_CRITICAL(&echoLock);
    if (!complete && micros() - pingStarted < ECHO_TIMEOUT_US) return;
    awaitingEcho = false;
    sensorKnown = true;
    distanceCm = complete ? width / 58.0f : 0;
    sensorOK = distanceCm >= 2.0f && distanceCm <= 400.0f;
    const bool present = sensorOK && distanceCm < 15.0f;
    const bool arrived = present && !objectPresent;
    objectPresent = present;
    if (arrived) emit("DROP_DETECTED");
  }

  if (now - lastPing < PING_MS) return;
  lastPing = now;
  portENTER_CRITICAL(&echoLock);
  echoComplete = false;
  echoHigh = false;
  portEXIT_CRITICAL(&echoLock);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  pingStarted = micros();
  awaitingEcho = true;
}

bool parseCommand(const char* line, size_t length, Command& command) {
  if (length == 1) { command.code = line[0]; return true; }
  if (length < 2 || line[0] != '{' || line[length - 1] != '}') return false;
  unsigned separators = 0;
  for (size_t i = 1; i + 1 < length; ++i) {
    if (line[i] == '{' || line[i] == '}') return false;
    if (line[i] == ':') ++separators;
  }
  JsonDocument doc;
  if (separators != 4 || deserializeJson(doc, line, length) || !doc.is<JsonObject>() || doc.size() != 4) return false;
  const JsonString code = doc["cmd"].as<JsonString>();
  if (code.isNull() || code.size() != 1 || !doc["seq"].is<uint32_t>() ||
      !doc["age_ms"].is<uint32_t>() || !doc["ttl_ms"].is<uint32_t>()) return false;
  command = {code.c_str()[0], doc["seq"].as<uint32_t>(), doc["age_ms"].as<uint32_t>(), doc["ttl_ms"].as<uint32_t>()};
  return command.sequence != 0;
}

void processSerial(uint32_t now, bool released) {
  static char line[128];
  static size_t length = 0;
  static bool discard = false;
  static uint32_t started = 0;
  if (length && now - started > 250) discard = true;
  for (int budget = 32; budget > 0 && Serial.available(); --budget) {
    const char ch = static_cast<char>(Serial.read());
    if (ch == '\n') {
      if (length && line[length - 1] == '\r') --length;
      if (length || discard) {
        const State beforeStopCheck = controller.state;
        controller.update(now, stopInterrupt || digitalRead(ESTOP) == LOW, sensorKnown, sensorOK, objectPresent);
        reportChange(beforeStopCheck);
        const State prior = controller.state;
        Command cmd{};
#ifdef PYROGATE_CONNECTED
        const bool allowed = !discard && length == 1 && (line[0] == 'X' || line[0] == 'E');
#else
        const bool allowed = !discard;
#endif
        const char* rejection = !allowed || !parseCommand(line, length, cmd)
          ? controller.reject("INVALID_CMD")
          : controller.apply(cmd, now, released && digitalRead(ESTOP) == HIGH && !stopInterrupt, sensorOK, objectPresent);
#ifdef PYROGATE_CONNECTED
        if (!rejection && cmd.code == 'X') controller.networkHeartbeat(now, sensorKnown, sensorOK);
#endif
        reportChange(prior);
        char code[] = {cmd.code, '\0'};
        if (rejection) emit(rejection);
        else emit("COMMAND_ACCEPTED", code);
      }
      length = 0;
      discard = false;
      // Re-check E-stop, sensor and watchdog between complete commands.
      break;
    }
    if (discard) continue;
    if (length == 0) started = now;
    if (length == sizeof(line) || ch == '\0') discard = true;
    else line[length++] = ch;
  }
}

#ifdef PYROGATE_CONNECTED
void processNetwork() {
  if (!connected::snapshotQueue || !connected::deliveryQueue) return;
  connected::Delivery delivery;
  if (xQueueReceive(connected::deliveryQueue, &delivery, 0) == pdTRUE) {
    const uint32_t now = millis();
    const State beforeStopCheck = controller.state;
    controller.update(now, stopInterrupt || digitalRead(ESTOP) == LOW, sensorKnown, sensorOK, objectPresent);
    reportChange(beforeStopCheck);
    const State prior = controller.state;
    const uint32_t elapsed = now - delivery.started;
    const char* rejection = nullptr;
    if (delivery.malformed) {
      rejection = controller.reject("INVALID_CMD");
    } else if (delivery.fresh && delivery.command.sequence) {
      // Bound response transit and queue wait before handing the lease to the controller.
      const uint32_t age = delivery.command.ageMs;
      delivery.command.ageMs = age >= COMMAND_TTL_MS || elapsed >= COMMAND_TTL_MS
        ? COMMAND_TTL_MS : age + elapsed;
      rejection = controller.applyConnected(delivery.command, delivery.angle, delivery.requested,
                                            now, sensorOK, objectPresent);
    } else if (delivery.fresh && elapsed < WATCHDOG_MS && now - delivery.received < connected::POLL_MS) {
      controller.networkHeartbeat(now, sensorKnown, sensorOK);
    }
    reportChange(prior);
    if (delivery.id[0]) {
      memcpy(networkAck.id, delivery.id, sizeof(networkAck.id));
      networkAck.sequence = delivery.command.sequence;
      networkAck.result = rejection ? rejection : "ACCEPTED";
      emit(rejection ? rejection : "COMMAND_ACCEPTED", delivery.id);
    } else if (rejection) {
      emit(rejection);
    }
  }
  const connected::Snapshot snapshot{controller.state, controller.lastSequence, sensorOK, distanceCm, networkAck};
  xQueueOverwrite(connected::snapshotQueue, &snapshot);
}
#endif

void setup() {
  Serial.setTxBufferSize(1024);
  Serial.begin(115200);
  pinMode(RED, OUTPUT);
  pinMode(GREEN, OUTPUT);
  pinMode(YELLOW, OUTPUT);
  pinMode(BUZZER, OUTPUT);
  pinMode(TRIG, OUTPUT);
  digitalWrite(TRIG, LOW);
  pinMode(ECHO, INPUT);
  pinMode(ESTOP, INPUT_PULLUP);
  attachInterrupt(ESTOP, onEstop, FALLING);
  attachInterrupt(ECHO, onEcho, CHANGE);
  flap.setPeriodHertz(50);
  flap.attach(SERVO, 500, 2400);
  const uint32_t now = millis();
  controller.begin(now);
  releasedSince = now;
  controller.update(now, digitalRead(ESTOP) == LOW, false, false, false);
  driveOutputs();
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setTimeOut(6);
  oledReady = display.begin(SSD1306_SWITCHCAPVCC, 0x3c, false, false);
  emit("BOOT");
#ifdef PYROGATE_CONNECTED
  controller.networkHeartbeat(millis());
  connected::begin();
#endif
}

void loop() {
  const uint32_t now = millis();
  // Clear a consumed edge before reading the pin; a later edge remains pending.
  const bool interrupted = __atomic_exchange_n(&stopInterrupt, false, __ATOMIC_RELAXED);
  const bool down = digitalRead(ESTOP) == LOW;
  if (stopWasDown || interrupted) releasedSince = now;
  stopWasDown = down;
  const State prior = controller.state;
  controller.update(now, down || interrupted, sensorKnown, sensorOK, objectPresent);
  reportChange(prior);

  readSonar(now);
  const State preSensor = controller.state;
  controller.update(now, false, sensorKnown, sensorOK, objectPresent);
  reportChange(preSensor);
  processSerial(now, !down && now - releasedSince >= 30);
#ifdef PYROGATE_CONNECTED
  processNetwork();
#endif

  const bool beep = alarmActive && now % 500 < 160;
  if (beep != buzzerOn) {
    buzzerOn = beep;
    if (beep) tone(BUZZER, 2100);
    else noTone(BUZZER);
  }

  static uint32_t lastDisplay = 0;
  if (oledReady && !awaitingEcho && now - lastDisplay >= 250) {
    lastDisplay = now;
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(1);
    display.setCursor(0, 0);
#ifdef PYROGATE_CONNECTED
    display.println("PYROGATE / WOKWI LINK");
#else
    display.println("PYROGATE / STANDALONE");
#endif
    display.println(stateName(controller.state));
    display.printf("Flap: %u deg\n", outputs(controller.state).angle);
    if (sensorOK) display.printf("Distance: %.1f cm\n", distanceCm);
    else display.println("Distance: --");
    display.display();
  }
  delay(5);
}
