#pragma once

#include "pyrogate_policy.h"

#ifdef PYROGATE_CONNECTED
#include "connected_secrets.h"
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <esp_random.h>

namespace connected {
using namespace pyrogate;

constexpr char DEVICE_ID[] = "wokwi-esp32-01";
constexpr uint32_t POLL_MS = 200, TELEMETRY_MS = 1500;

struct Ack {
  char id[33]{};
  uint64_t sequence = 0;
  const char* result = nullptr;
};

struct Snapshot {
  State state = State::Idle;
  uint64_t lastSequence = 0;
  bool sensorOK = false;
  float distance = 0;
  Ack ack;
};

struct Delivery {
  uint32_t started = 0, received = 0;
  bool fresh = false, malformed = false;
  Command command{};
  State requested = State::Idle;
  uint8_t angle = 90;
  char id[33]{};
};

inline QueueHandle_t snapshotQueue = nullptr;
inline QueueHandle_t deliveryQueue = nullptr;
inline char bootId[33]{};

inline bool idValid(const char* id) {
  return id && strlen(id) == 32 && strspn(id, "0123456789abcdef") == 32;
}

inline bool equal(JsonVariantConst value, const char* expected) {
  const char* actual = value.as<const char*>();
  return actual && strcmp(actual, expected) == 0;
}

inline int exchange(HTTPClient& http, WiFiClientSecure& socket, const String& route, const String* body, String* response) {
  if (!http.begin(socket, String(PYROGATE_BACKEND_URL) + route)) return 0;
  http.addHeader("X-Device-Token", PYROGATE_DEVICE_TOKEN);
  if (body) http.addHeader("Content-Type", "application/json");
  const int status = body ? http.POST(*body) : http.GET();
  if (response && status == 200 && http.getSize() > 0 && http.getSize() <= 1024) {
    *response = http.getString();
  }
  if (status <= 0) {
    http.end();
    socket.stop();
  } else {
    http.end();
  }
  return status;
}

inline void decodePoll(const String& response, Delivery& delivery) {
  JsonDocument doc;
  if (response.isEmpty() || response[0] != '{' || response[response.length() - 1] != '}' ||
      deserializeJson(doc, response) || !doc.is<JsonObject>() ||
      !equal(doc["device_id"], DEVICE_ID) || !equal(doc["boot_id"], bootId) ||
      !doc["has_new_command"].is<bool>()) {
    delivery.malformed = true;
    return;
  }
  if (!doc["has_new_command"].as<bool>()) {
    delivery.fresh = doc.size() == 3;
    delivery.malformed = !delivery.fresh;
    return;
  }

  const char* id = doc["command_id"].as<const char*>();
  const JsonString code = doc["cmd"].as<JsonString>();
  const uint64_t seq = doc["seq"].as<uint64_t>();
  if (!idValid(id) || !doc["seq"].is<uint64_t>() || seq == 0 || seq > 9007199254740991ULL) {
    delivery.malformed = true;
    return;
  }
  memcpy(delivery.id, id, sizeof(delivery.id));
  delivery.command.sequence = seq;
  if (doc.size() != 16 || code.isNull() || code.size() != 1 || !doc["age_ms"].is<uint32_t>() ||
      !doc["ttl_ms"].is<uint32_t>() || !doc["servo_deg"].is<uint8_t>() ||
      !doc["expired"].is<bool>() || doc["expired"].as<bool>() ||
      !doc["issued_at_utc"].is<const char*>() || !doc["expires_at_utc"].is<const char*>() ||
      !doc["event_id"].is<const char*>() || !doc["reason"].is<const char*>() ||
      !allowsConnectedSource(doc["decision_source"].as<const char*>(), code.c_str()[0])) {
    delivery.malformed = true;
    return;
  }
  delivery.command = {code.c_str()[0], seq, doc["age_ms"].as<uint32_t>(), doc["ttl_ms"].as<uint32_t>()};
  constexpr State routes[] = {State::Quarantine, State::Recycle, State::Hold};
  for (State route : routes) {
    if (equal(doc["safety_state"], stateName(route))) delivery.requested = route;
  }
  delivery.angle = doc["servo_deg"].as<uint8_t>();
  delivery.fresh = true;
}

inline String telemetry(const Snapshot& snapshot, uint32_t sampleSequence) {
  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["source_mode"] = "WOKWI_SIMULATION";
  doc["boot_id"] = bootId;
  doc["sample_seq"] = sampleSequence;
  if (snapshot.sensorOK) doc["distance_cm"] = snapshot.distance;
  else doc["distance_cm"] = nullptr;
  doc["servo_deg"] = outputs(snapshot.state).angle;
  doc["safety_state"] = stateName(snapshot.state);
  doc["estop_active"] = snapshot.state == State::Estop;
  doc["watchdog_ok"] = snapshot.state != State::CommFault;
  doc["last_cmd_seq"] = snapshot.lastSequence;
  if (snapshot.ack.result) {
    JsonObject ack = doc["acknowledgement"].to<JsonObject>();
    ack["command_id"] = snapshot.ack.id;
    ack["seq"] = snapshot.ack.sequence;
    ack["result"] = snapshot.ack.result;
  }
  String body;
  serializeJson(doc, body);
  return body;
}

inline void run(void*) {
  WiFiClientSecure socket;
  socket.setCACert(PYROGATE_ROOT_CA);
  socket.setHandshakeTimeout(15);
  HTTPClient http;
  http.setReuse(true);
  http.setConnectTimeout(15000);
  http.setTimeout(15000);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin("Wokwi-GUEST", "", 6);
  uint32_t sampleSequence = 0, lastTelemetry = 0, lastPoll = 0;
  uint64_t reportedAck = 0;
  State reportedState = State::Idle;
  bool ready = false;
  bool clockStarted = false;

  for (;;) {
    Snapshot snapshot;
    const bool hasWifi = WiFi.status() == WL_CONNECTED;
    if (hasWifi && !clockStarted) configTime(0, 0, "pool.ntp.org", "time.cloudflare.com");
    clockStarted = hasWifi;
    if (hasWifi && time(nullptr) >= 1700000000 &&
        xQueuePeek(snapshotQueue, &snapshot, 0) == pdTRUE) {
      const uint32_t now = millis();
      if (!ready || now - lastTelemetry >= TELEMETRY_MS ||
          snapshot.ack.sequence != reportedAck || snapshot.state != reportedState) {
        lastTelemetry = now;
        const String body = telemetry(snapshot, ++sampleSequence);
        ready = exchange(http, socket, "/api/v1/device/telemetry", &body, nullptr) == 200;
        reportedAck = snapshot.ack.sequence;
        reportedState = snapshot.state;
      }
      if (ready && millis() - lastPoll >= POLL_MS) {
        Delivery delivery;
        lastPoll = delivery.started = millis();
        const String route = String("/api/v1/device/command?device_id=") + DEVICE_ID +
                             "&boot_id=" + bootId + "&last_seq=" + String(snapshot.lastSequence);
        String response;
        int status = exchange(http, socket, route, nullptr, &response);
        delivery.received = millis();
        if (status == 200) {
          decodePoll(response, delivery);
          xQueueSend(deliveryQueue, &delivery, 0);
        } else {
          ready = false;
        }
      }
    } else {
      ready = false;
      http.end();
      socket.stop();
    }
    vTaskDelay(pdMS_TO_TICKS(ready ? 30 : 250));
  }
}

inline void begin() {
  if (strncmp(PYROGATE_BACKEND_URL, "https://", 8) != 0) return;
  for (size_t i = 0; i < 4; ++i) {
    snprintf(bootId + i * 8, 9, "%08lx", static_cast<unsigned long>(esp_random()));
  }
  snapshotQueue = xQueueCreate(1, sizeof(Snapshot));
  deliveryQueue = xQueueCreate(2, sizeof(Delivery));
  if (snapshotQueue && deliveryQueue) xTaskCreatePinnedToCore(run, "device-https", 12288, nullptr, 1, nullptr, 1);
}
}
#endif
