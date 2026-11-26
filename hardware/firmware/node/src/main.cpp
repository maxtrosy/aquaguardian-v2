// AquaGuardian - nodo LoRaWAN de poza
//
// Ciclo: despertar -> encender sensores -> estabilizar -> medir (mediana de 5)
//        -> enviar 11 bytes por LoRaWAN -> apagar sensores -> dormir.
//
// Con -DSIMULATION (entorno "wokwi") no usa la radio: imprime el paquete en hex
// para poder probar sensores, conversiones y formato en el simulador Wokwi.

#include <Arduino.h>
#include <DallasTemperature.h>
#include <OneWire.h>
#include <Preferences.h>

#include "aquanode.h"
#include "config.h"

#ifndef SIMULATION
#include <RadioLib.h>
#endif

static OneWire oneWire(PIN_ONEWIRE);
static DallasTemperature ds18b20(&oneWire);
static aq_calibration_t calibration;

RTC_DATA_ATTR static uint8_t intervalMin = DEFAULT_INTERVAL_MIN;
RTC_DATA_ATTR static uint32_t bootCount = 0;

#ifndef SIMULATION
static SX1262 radio = new Module(PIN_LORA_NSS, PIN_LORA_DIO1, PIN_LORA_RST, PIN_LORA_BUSY);
static LoRaWANNode node(&radio, &AU915, LORAWAN_SUBBAND);
RTC_DATA_ATTR static uint8_t rtcSession[RADIOLIB_LORAWAN_SESSION_BUF_SIZE];
RTC_DATA_ATTR static bool haveSession = false;
#endif

static void loadCalibration() {
  aq_default_calibration(&calibration);
  Preferences prefs;
  if (prefs.begin("aqcal", true)) {
    calibration.ph_v7_mv = prefs.getFloat("ph7", calibration.ph_v7_mv);
    calibration.ph_v4_mv = prefs.getFloat("ph4", calibration.ph_v4_mv);
    calibration.do_cal_mv = prefs.getFloat("do_mv", calibration.do_cal_mv);
    calibration.do_cal_temp = prefs.getFloat("do_t", calibration.do_cal_temp);
    prefs.end();
  }
}

static float readMedianMv(uint8_t pin) {
  float s[SAMPLES];
  for (int i = 0; i < SAMPLES; i++) {
    s[i] = (float)analogReadMilliVolts(pin);
    delay(200);
  }
  return aq_median(s, SAMPLES);
}

static float readTemperature() {
  ds18b20.begin();
  float s[SAMPLES];
  int ok = 0;
  for (int i = 0; i < SAMPLES; i++) {
    ds18b20.requestTemperatures();
    float t = ds18b20.getTempCByIndex(0);
    if (t != DEVICE_DISCONNECTED_C && t > -20.0f && t < 60.0f) s[ok++] = t;
  }
  return ok ? aq_median(s, ok) : NAN;
}

static aq_reading_t measure() {
  aq_reading_t r = {};
  digitalWrite(PIN_SENSOR_EN, HIGH);
  delay(SENSOR_WARMUP_MS);

  r.temperature_c = readTemperature();
  float tempForComp = isnan(r.temperature_c) ? 25.0f : r.temperature_c;

  float phMv = readMedianMv(PIN_PH);
  float doMv = readMedianMv(PIN_DO);
  float turbMv = readMedianMv(PIN_TURB) * TURB_DIVIDER;

  // Una sonda desconectada deja el pin cerca de 0 V: se marca como fallo.
  r.ph = phMv < 50.0f ? NAN : aq_ph_from_mv(phMv, tempForComp, &calibration);
  r.do_mg_l = doMv < 5.0f ? NAN : aq_do_from_mv(doMv, tempForComp, &calibration);
  r.turbidity_ntu = turbMv < 100.0f ? NAN : aq_turbidity_from_mv(turbMv);

  digitalWrite(PIN_SENSOR_EN, LOW);
  r.battery_mv = aq_battery_mv(readMedianMv(PIN_VBAT));
  return r;
}

static void printReading(const aq_reading_t &r, const uint8_t *payload, size_t len) {
  Serial.printf("[#%lu] T=%.2f C  pH=%.2f  OD=%.2f mg/L  Turb=%.1f NTU  Bat=%u mV  flags=0x%02X\n",
                (unsigned long)bootCount, r.temperature_c, r.ph, r.do_mg_l, r.turbidity_ntu,
                r.battery_mv, r.flags);
  Serial.print("payload: ");
  for (size_t i = 0; i < len; i++) Serial.printf("%02X", payload[i]);
  Serial.println();
}

static void handleDownlink(uint8_t port, const uint8_t *data, size_t len) {
  // Puerto 3, 1 byte: nuevo intervalo en minutos (1-60). El puente manda 5 de noche y 10 de día.
  if (port == AQ_FPORT_CONFIG && len >= 1 && data[0] >= 1 && data[0] <= 60) {
    intervalMin = data[0];
    Serial.printf("Nuevo intervalo: %u min\n", intervalMin);
  }
}

#ifndef SIMULATION
static bool sendLoRaWAN(const uint8_t *payload, size_t len) {
  if (radio.begin() != RADIOLIB_ERR_NONE) {
    Serial.println("Radio SX1262 no responde");
    return false;
  }
  uint64_t joinEUI = LORAWAN_JOIN_EUI;
  uint64_t devEUI = LORAWAN_DEV_EUI;
  uint8_t appKey[] = LORAWAN_APP_KEY;
  uint8_t nwkKey[] = LORAWAN_NWK_KEY;
  node.beginOTAA(joinEUI, devEUI, nwkKey, appKey);

  // Los nonces deben sobrevivir cortes de energía (DevNonce no se puede repetir): van en NVS.
  Preferences prefs;
  prefs.begin("lorawan", false);
  uint8_t nonces[RADIOLIB_LORAWAN_NONCES_BUF_SIZE];
  if (prefs.getBytes("nonces", nonces, sizeof(nonces)) == sizeof(nonces)) {
    node.setBufferNonces(nonces);
  }
  if (haveSession) node.setBufferSession(rtcSession);

  int16_t state = node.activateOTAA();
  if (state != RADIOLIB_LORAWAN_NEW_SESSION && state != RADIOLIB_LORAWAN_SESSION_RESTORED) {
    Serial.printf("Join falló (%d)\n", state);
    prefs.putBytes("nonces", node.getBufferNonces(), RADIOLIB_LORAWAN_NONCES_BUF_SIZE);
    prefs.end();
    haveSession = false;
    return false;
  }

  uint8_t down[16];
  size_t downLen = 0;
  LoRaWANEvent_t evDown;
  state = node.sendReceive(payload, len, AQ_FPORT_DATA, down, &downLen, false, nullptr, &evDown);
  if (state > 0 && downLen > 0) handleDownlink(evDown.fPort, down, downLen);

  memcpy(rtcSession, node.getBufferSession(), RADIOLIB_LORAWAN_SESSION_BUF_SIZE);
  haveSession = true;
  prefs.putBytes("nonces", node.getBufferNonces(), RADIOLIB_LORAWAN_NONCES_BUF_SIZE);
  prefs.end();
  radio.sleep();
  return state >= 0;
}
#endif

void setup() {
  Serial.begin(115200);
  delay(200);
  bootCount++;
  pinMode(PIN_SENSOR_EN, OUTPUT);
  digitalWrite(PIN_SENSOR_EN, LOW);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);  // rango ~0-3.1 V
  loadCalibration();

  aq_reading_t r = measure();
  uint8_t payload[AQ_PAYLOAD_LEN];
  size_t len = aq_encode(&r, payload);
  printReading(r, payload, len);

#ifdef SIMULATION
  uint64_t sleepUs = (uint64_t)SIM_INTERVAL_S * 1000000ULL;
#else
  bool ok = sendLoRaWAN(payload, len);
  Serial.println(ok ? "Enviado" : "No enviado");
  uint64_t sleepUs = (uint64_t)intervalMin * 60ULL * 1000000ULL;
#endif
  Serial.flush();
  esp_sleep_enable_timer_wakeup(sleepUs);
  esp_deep_sleep_start();
}

void loop() {}
